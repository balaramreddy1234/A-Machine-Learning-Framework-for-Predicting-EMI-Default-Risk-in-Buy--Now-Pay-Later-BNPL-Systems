import os
import sys
import zipfile
# --- 0. PATH FIX FOR PRODUCTION ---
# Ensures 'database', 'utils', and 'ml' are found when running on Render
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.append(BASE_DIR)

import joblib
import pandas as pd
import pytz
import sqlite3
import pdfplumber
import io
from datetime import datetime, timedelta
from flask import Flask, request, jsonify, session, send_from_directory, send_file, redirect, url_for
from flask_cors import CORS
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from functools import wraps
import re
import uuid

# --- 1. LOCAL MODULE IMPORTS ---
from database.db_connection import get_db, close_db
from database.init_db import init_database
from utils.risk_score import classify_risk
from utils.pdf_generator import create_visual_report, create_structured_report, create_batch_report_pdf
# Added DB_PATH to imports to prevent database initialization errors
from config import UPLOAD_FOLDER, REPORT_FOLDER, DB_PATH

app = Flask(__name__)
# Keep the secret key consistent for session persistence
app.secret_key = os.environ.get("SESSION_KEY", "bnpl_ultra_secure_key_telangana_2026")
app.teardown_appcontext(close_db)

# --- 2. GLOBAL CONFIGURATION ---
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    PERMANENT_SESSION_LIFETIME=timedelta(hours=24),
    MAX_CONTENT_LENGTH=16 * 1024 * 1024  # 16MB Upload Limit
)

CORS(app, supports_credentials=True)

IST = pytz.timezone("Asia/Kolkata")

# --- 3. DATABASE AUTO-MIGRATOR ---
def apply_migrations():
    db = get_db()
    # Migration logic for SQLite compatibility
    schema_map = {
        "predictions": [
            ("filename", "TEXT"), ("high_risk_count", "INTEGER"), 
            ("medium_risk_count", "INTEGER"),
            ("low_risk_count", "INTEGER"), ("total_count", "INTEGER"),
            ("probability", "REAL"), ("report_path", "TEXT"),
            ("income", "REAL"), ("loan", "REAL"), ("emi", "REAL"),
            ("tenure", "INTEGER"), ("ontime", "INTEGER"), ("delays", "INTEGER"),
            ("credit", "INTEGER"), ("risk", "TEXT"), ("source", "TEXT")
        ],
        "users": [
            ("age", "INTEGER"), ("address", "TEXT"), 
            ("profile_photo", "TEXT"), ("profile_image", "TEXT"),
            ("mobile", "TEXT"), ("last_login", "TIMESTAMP"), ("updated_at", "TIMESTAMP"),
            ("full_name", "TEXT"), ("theme_preference", "TEXT")
        ]
    }

    for table, columns in schema_map.items():
        for col_name, col_type in columns:
            try:
                db.execute(f"ALTER TABLE {table} ADD COLUMN {col_name} {col_type}")
            except Exception:
                pass 
    
    db.execute("""CREATE TABLE IF NOT EXISTS feedback (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER, name TEXT, email TEXT, 
        category TEXT, details TEXT, 
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""")
    
    db.commit()

# Initialize DB on start
try:
    init_database()
    apply_migrations()
except Exception as e:
    print(f"[WARNING] Migration/Init Warning: {e}")

# --- 4. PATHS & ML MODEL LOADING ---
FRONTEND_DIR = os.path.abspath(os.path.join(BASE_DIR, "..", "frontend"))
PROFILE_PIC_DIR = os.path.join(UPLOAD_FOLDER, "profile")

os.makedirs(PROFILE_PIC_DIR, exist_ok=True)
os.makedirs(REPORT_FOLDER, exist_ok=True)

ALLOWED_IMAGE_EXTENSIONS = {"jpg", "jpeg", "png", "webp"}
MAX_IMAGE_SIZE = 2 * 1024 * 1024  # 2 MB

try:
    MODEL_DIR = os.path.join(BASE_DIR, "models")
    model = joblib.load(os.path.join(MODEL_DIR, "random_forest_model.pkl"))
    scaler = joblib.load(os.path.join(MODEL_DIR, "scaler.pkl"))
    print("[OK] System Ready: ML Random Forest Model & Scaler Loaded")
except Exception as e:
    model = None
    scaler = None
    print(f"[ERROR] Critical Error: ML Assets could not be loaded: {e}")

# --- 5. CORE UTILITY FUNCTIONS ---

def format_time(ts):
    if not ts: return "N/A"
    try:
        # Handles various SQLite timestamp formats
        if " " in ts and "T" not in ts:
            dt = datetime.strptime(ts.split(".")[0], "%Y-%m-%d %H:%M:%S")
        else:
            dt = datetime.fromisoformat(ts.replace(" ", "T").split(".")[0])
            
        dt = dt.replace(tzinfo=pytz.UTC)
        ist_dt = dt.astimezone(IST)
        return ist_dt.strftime("%d-%m-%Y %I:%M %p")
    except Exception as e:
        return ts

def generate_smart_suggestion(row):
    try:
        income = float(row.get('income', 0) or 0)
        loan = float(row.get('loan', 0) or 0)
        emi = float(row.get('emi', 0) or 0)
        tenure = float(row.get('tenure', 1) or 1)
        credit = float(row.get('credit', 0) or 0)
        delays = float(row.get('delays', 0) or 0)

        if income > 0 and loan > (income * tenure):
            return f"Capacity exceeded. Max recommended: ₹{int(income * tenure * 0.7)}."
        if income > 0 and emi > (income * 0.5):
            return "High EMI burden (>50%). Consider a longer tenure."
        if credit < 650:
            return "CIBIL score low. Avoid fresh credit inquiries for 6 months."
        if delays > 3:
            return "Frequent delays detected. Focus on consistent repayment history."
        return "Financial profile appears healthy. Proceeding with standard verification."
    except Exception:
        return "Manual review required."

# --- 5. PROFILE & IMAGE UTILITIES ---

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_IMAGE_EXTENSIONS


def normalize_text(value):
    return value.strip() if isinstance(value, str) else ''


def is_valid_email(email):
    return bool(re.match(r'^[^\s@]+@[^\s@]+\.[^\s@]+$', email or ''))


def validate_password_strength(password):
    return (
        isinstance(password, str)
        and len(password) >= 8
        and re.search(r'[A-Z]', password)
        and re.search(r'[a-z]', password)
        and re.search(r'[0-9]', password)
        and re.search(r'[^A-Za-z0-9]', password)
    )


def build_image_filename(filename):
    extension = filename.rsplit('.', 1)[1].lower()
    return f"profile_{uuid.uuid4().hex}.{extension}"


def get_profile_row(db, user_id):
    return db.execute(
        "SELECT id, name, full_name, email, age, address, profile_photo, profile_image FROM users WHERE id=?",
        (user_id,)
    ).fetchone()

# --- 6. AUTHENTICATION ---

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "user_id" not in session:
            return jsonify(error="Unauthorized", status=401), 401
        return f(*args, **kwargs)
    return decorated_function

@app.route("/auth/check")
def check_auth():
    if "user_id" in session:
        db = get_db()
        user = db.execute("SELECT name, full_name, theme_preference FROM users WHERE id=?", (session["user_id"],)).fetchone()
        if user:
            user_dict = dict(user)
            theme = user_dict.get("theme_preference") or "default"
            username = user_dict.get("full_name") or user_dict.get("name") or session.get("user_name", "User")
            return jsonify(logged_in=True, username=username, theme=theme)
        else:
            session.clear()
    return jsonify(logged_in=False)

@app.route("/register", methods=["POST"])
def register():
    data = request.get_json(silent=True) or {}
    db = get_db()
    name = normalize_text(data.get("name"))
    email = normalize_text(data.get("email")).lower()
    password = data.get("password")

    if not name or not email or not password:
        return jsonify(success=False, message="All fields are required"), 400
    if not is_valid_email(email):
        return jsonify(success=False, message="Please enter a valid email"), 400
    if not validate_password_strength(password):
        return jsonify(success=False, message="Password does not meet strength requirements"), 400

    existing = db.execute("SELECT id FROM users WHERE LOWER(email) = ?", (email,)).fetchone()
    if existing:
        return jsonify(success=False, message="Email already registered"), 400

    hashed_pw = generate_password_hash(password)
    try:
        now_str = datetime.now(IST).strftime('%Y-%m-%d %H:%M:%S')
        db.execute("INSERT INTO users (name, full_name, email, password, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?)",
                   (name, name, email, hashed_pw, now_str, now_str))
        db.commit()
        user = db.execute("SELECT id FROM users WHERE LOWER(email) = ?", (email,)).fetchone()
        session.permanent = True
        session["user_id"] = user["id"]
        session["user_name"] = name
        return jsonify(success=True, message="Account created successfully")
    except Exception as e:
        return jsonify(success=False, message="Unable to create account. Please try again."), 500

@app.route("/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}
    db = get_db()
    email = normalize_text(data.get("email")).lower()
    password = data.get("password")

    if not email or not password:
        return jsonify(success=False, message="Email and password are required"), 400

    user = db.execute("SELECT * FROM users WHERE LOWER(email)=?", (email,)).fetchone()
    if user:
        user_dict = dict(user)
        is_pw_valid = False
        try:
            is_pw_valid = check_password_hash(user_dict["password"], password)
        except Exception:
            pass
        if not is_pw_valid and user_dict["password"] == password:
            is_pw_valid = True

        if is_pw_valid:
            session.permanent = True
            session["user_id"] = user_dict["id"]
            session["user_name"] = user_dict.get("full_name") or user_dict.get("name") or "User"
            
            now_str = datetime.now(IST).strftime('%Y-%m-%d %H:%M:%S')
            db.execute("UPDATE users SET last_login = ? WHERE id = ?", (now_str, user_dict["id"]))
            db.commit()
            
            theme = user_dict.get("theme_preference") or "default"
            return jsonify(success=True, name=session["user_name"], theme=theme)

    return jsonify(success=False, message="Incorrect email or password"), 401

@app.route("/logout", methods=["GET", "POST"])
def logout():
    session.clear()
    return jsonify(success=True)

# --- 7. USER PROFILE ---

def build_profile_response(user_row):
    if not user_row:
        return None

    display_name = normalize_text(user_row["full_name"] or user_row["name"])
    profile_image = user_row["profile_image"] or user_row["profile_photo"]
    return {
        "name": display_name,
        "email": normalize_text(user_row["email"]),
        "age": user_row["age"] or "",
        "address": normalize_text(user_row["address"] or ""),
        "photo": profile_image,
        "mobile": normalize_text(user_row["mobile"] or "")
    }

@app.route("/uploads/profile/<path:filename>")
@login_required
def serve_profile_image(filename):
    return send_from_directory(PROFILE_PIC_DIR, filename)

@app.route("/api/profile", methods=["GET"])
@login_required
def api_get_profile():
    db = get_db()
    user_row = db.execute("SELECT name, full_name, email, age, address, profile_photo, profile_image, mobile FROM users WHERE id=?", 
                           (session["user_id"],)).fetchone()
    profile = build_profile_response(user_row)
    if not profile:
        return jsonify(success=False, error="User profile not found"), 404
    return jsonify(success=True, profile=profile)

@app.route("/user/profile")
@login_required
def get_profile():
    profile_response = api_get_profile()
    return profile_response

@app.route("/api/profile", methods=["PUT", "POST", "PATCH"])
@login_required
def api_update_profile():
    db = get_db()
    if request.method == "PUT":
        form = request.form
        files = request.files
    else:
        form = request.form
        files = request.files

    full_name = normalize_text(form.get("full_name") or form.get("name") or "")
    email = normalize_text(form.get("email"))
    age = form.get("age")
    address = normalize_text(form.get("address") or "")
    photo = files.get("image") or files.get("photo")

    if not full_name:
        return jsonify(success=False, error="Name cannot be empty"), 400
    if not email or not is_valid_email(email):
        return jsonify(success=False, error="Email must be valid"), 400
    try:
        age_value = int(age) if age is not None and str(age).strip() != "" else None
    except ValueError:
        return jsonify(success=False, error="Age must be a number"), 400
    if age_value is None or age_value < 18 or age_value > 100:
        return jsonify(success=False, error="Age must be between 18 and 100"), 400
    if not address:
        return jsonify(success=False, error="Address cannot be empty"), 400

    user_row = get_profile_row(db, session["user_id"])
    if not user_row:
        return jsonify(success=False, error="User not found"), 404

    new_filename = None
    if photo:
        if not allowed_file(photo.filename):
            return jsonify(success=False, error="Only jpg, jpeg, png, webp files are allowed"), 400
        photo.stream.seek(0, os.SEEK_END)
        size = photo.stream.tell()
        photo.stream.seek(0)
        if size > MAX_IMAGE_SIZE:
            return jsonify(success=False, error="Image must be 2MB or smaller"), 400

        filename = secure_filename(photo.filename)
        new_filename = build_image_filename(filename)
        save_path = os.path.join(PROFILE_PIC_DIR, new_filename)
        photo.save(save_path)

    try:
        if new_filename:
            old_image = user_row["profile_image"] or user_row["profile_photo"]
            if old_image and old_image != new_filename:
                old_path = os.path.join(PROFILE_PIC_DIR, old_image)
                if os.path.exists(old_path):
                    os.remove(old_path)
            db.execute("UPDATE users SET profile_image = ?, profile_photo = ? WHERE id = ?", (new_filename, new_filename, session["user_id"]))

        db.execute(
            "UPDATE users SET name=?, full_name=?, email=?, age=?, address=?, updated_at=? WHERE id=?",
            (
                full_name,
                full_name,
                email,
                age_value,
                address,
                datetime.now(IST).strftime('%Y-%m-%d %H:%M:%S'),
                session["user_id"]
            )
        )
        db.commit()
        session["user_name"] = full_name
        return jsonify(success=True)
    except Exception as e:
        return jsonify(success=False, error=str(e)), 500

@app.route("/user/update", methods=["POST"])
@login_required
def update_profile():
    return api_update_profile()

@app.route("/api/user/theme", methods=["POST", "PUT"])
@login_required
def update_user_theme():
    data = request.get_json(silent=True) or request.form or {}
    theme = normalize_text(data.get("theme") or "default")
    db = get_db()
    try:
        db.execute("UPDATE users SET theme_preference = ? WHERE id = ?", (theme, session["user_id"]))
        db.commit()
        return jsonify(success=True, theme=theme)
    except Exception as e:
        return jsonify(success=False, error=str(e)), 500

@app.route("/api/change-password", methods=["PUT", "POST", "PATCH"])
@login_required
def change_password():
    data = request.get_json(silent=True) or request.form or {}
    current_password = data.get("current_password") or data.get("currentPassword")
    new_password = data.get("new_password") or data.get("newPassword")
    confirm_password = data.get("confirm_password") or data.get("confirmPassword")

    if not current_password or not new_password or not confirm_password:
        return jsonify(success=False, error="All password fields are required"), 400
    if new_password != confirm_password:
        return jsonify(success=False, error="Confirm password must match"), 400
    if not validate_password_strength(new_password):
        return jsonify(success=False, error="New password must be at least 8 characters and include uppercase, lowercase, number, and special symbol"), 400

    db = get_db()
    user_row = db.execute("SELECT password FROM users WHERE id = ?", (session["user_id"],)).fetchone()
    if not user_row:
        return jsonify(success=False, error="User profile not found"), 404

    is_current_valid = False
    try:
        is_current_valid = check_password_hash(user_row["password"], current_password)
    except Exception:
        pass
    if not is_current_valid and user_row["password"] == current_password:
        is_current_valid = True

    if not is_current_valid:
        return jsonify(success=False, error="Current password is incorrect"), 401

    hashed_password = generate_password_hash(new_password)
    try:
        db.execute("UPDATE users SET password = ?, updated_at = ? WHERE id = ?",
                   (hashed_password, datetime.now(IST).strftime('%Y-%m-%d %H:%M:%S'), session["user_id"]))
        db.commit()
        return jsonify(success=True, message="Password updated successfully")
    except Exception as e:
        return jsonify(success=False, error=str(e)), 500

# --- 8. ML PREDICTIONS ---

@app.route("/predict", methods=["POST"])
@login_required
def predict():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(success=False, error="A JSON request body is required"), 400
    try:
        data['name'] = session.get("user_name", "User")
        vals = {k: float(data.get(k, 0) or 0) for k in ["income", "loan", "emi", "tenure", "ontime", "delays", "credit"]}
        missing = [key for key in vals if key not in data or data.get(key) in (None, "")]
        if missing:
            return jsonify(success=False, error=f"Missing required fields: {', '.join(missing)}"), 400
        if any(value < 0 for value in vals.values()):
            return jsonify(success=False, error="Financial values cannot be negative"), 400
        if vals["income"] <= 0:
            return jsonify(success=False, error="Income must be greater than zero"), 400
        if vals["tenure"] <= 0:
            return jsonify(success=False, error="Tenure must be greater than zero"), 400
        if model is None or scaler is None:
            return jsonify(success=False, error="ML model is unavailable"), 503
        income_s = vals["income"] if vals["income"] > 0 else 1
        total_p = (vals["ontime"] + vals["delays"]) if (vals["ontime"] + vals["delays"]) > 0 else 1

        input_df = pd.DataFrame([{
            **vals, 
            "emi_income_ratio": vals["emi"] / income_s, 
            "delay_ratio": vals["delays"] / total_p
        }])

        feature_order = ['income', 'loan', 'emi', 'tenure', 'ontime', 'delays', 'credit', 'emi_income_ratio', 'delay_ratio']
        input_df = input_df[feature_order]

        scaled_input = scaler.transform(input_df)
        prob = float(model.predict_proba(scaled_input)[0][1])

        risk = classify_risk(prob)
        suggestion = generate_smart_suggestion(vals)

        if (vals["emi"]/income_s > 0.60 and vals["credit"] < 600) or (vals["ontime"] == 0 and vals["delays"] >= 6):
            risk = "HIGH RISK"

        pdf_name = f"report_{session['user_id']}_{os.urandom(3).hex()}.pdf"
        data['timestamp'] = datetime.now(IST).strftime("%Y-%m-%d %I:%M:%S %p")
        create_visual_report(data, prob, risk, os.path.join(REPORT_FOLDER, pdf_name))

        db = get_db()
        db.execute("""INSERT INTO predictions (user_id, source, income, loan, emi, tenure, ontime, delays, credit, risk, probability, report_path, created_at) 
                      VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                   (session["user_id"], 'manual', vals["income"], vals["loan"], vals["emi"], vals["tenure"], vals["ontime"], vals["delays"], vals["credit"], risk, prob, pdf_name, datetime.now(pytz.UTC).strftime('%Y-%m-%d %H:%M:%S')))
        db.commit()
        return jsonify(success=True, risk=risk, probability=prob, report_url=pdf_name, suggestion=suggestion)
    except Exception as e: return jsonify(success=False, error=str(e)), 500

@app.route("/upload", methods=["POST"])
@login_required
def upload():
    file = request.files.get("file")
    if not file or not file.filename:
        return jsonify(success=False, error="No file uploaded"), 400
    if model is None or scaler is None:
        return jsonify(success=False, error="ML model is unavailable"), 503
    
    filename = file.filename.lower()
    try:
        if filename.endswith('.csv'):
            raw_bytes = file.read()
            if not raw_bytes or not raw_bytes.strip():
                return jsonify(success=False, error="Uploaded CSV file is empty"), 400
            df = None
            for enc in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
                try:
                    df = pd.read_csv(io.BytesIO(raw_bytes), encoding=enc)
                    break
                except UnicodeDecodeError:
                    continue
            if df is None:
                return jsonify(success=False, error="Unable to decode CSV file encoding"), 400
        elif filename.endswith('.pdf'):
            extracted_rows = []
            header_row = None
            with pdfplumber.open(file) as pdf:
                for page in pdf.pages:
                    tables = page.extract_tables() or []
                    if not tables:
                        fallback = page.extract_table({"horizontal_strategy": "text", "vertical_strategy": "text"})
                        if fallback:
                            tables = [fallback]
                    for table in tables:
                        for row in table:
                            if not row or not any(cell is not None and str(cell).strip() for cell in row):
                                continue
                            cleaned = [str(c).replace('\n', ' ').strip() if c is not None else '' for c in row]
                            norm = [re.sub(r'[^a-z0-9]+', '', c.lower()) for c in cleaned]
                            if header_row is None and any(k in norm for k in ('income', 'monthlyincome', 'loan', 'loanamount', 'credit', 'creditscore', 'cibil')):
                                header_row = cleaned
                            elif header_row is not None and norm != [re.sub(r'[^a-z0-9]+', '', h.lower()) for h in header_row]:
                                if len(cleaned) == len(header_row):
                                    extracted_rows.append(cleaned)
            if not header_row or not extracted_rows:
                return jsonify(success=False, error="No valid data table found in PDF"), 400
            df = pd.DataFrame(extracted_rows, columns=header_row)
        else:
            return jsonify(success=False, error="Unsupported file format. Please upload a CSV or PDF file."), 400

        # Normalize headers and map common spreadsheet aliases
        df.columns = [re.sub(r'\s+', ' ', str(c).replace('\ufeff', '').lower().replace('\n', ' ')).strip() for c in df.columns]
        df = df.loc[:, ~df.columns.str.contains('^unnamed|^$|none', na=False)]

        col_aliases = {
            'monthly income': 'income',
            'monthly_income': 'income',
            'total loan': 'loan',
            'total loan amount': 'loan',
            'loan amount': 'loan',
            'loan_amount': 'loan',
            'monthly emi': 'emi',
            'monthly_emi': 'emi',
            'emi amount': 'emi',
            'loan tenure': 'tenure',
            'loan_tenure': 'tenure',
            'tenure (months)': 'tenure',
            'tenure months': 'tenure',
            'on-time': 'ontime',
            'on time': 'ontime',
            'on_time': 'ontime',
            'ontime payments': 'ontime',
            'on-time payments': 'ontime',
            'on time emi payments': 'ontime',
            'on-time emi payments': 'ontime',
            'delayed': 'delays',
            'delayed payments': 'delays',
            'delayed emi payments': 'delays',
            'past delays': 'delays',
            'credit score': 'credit',
            'credit_score': 'credit',
            'cibil': 'credit',
            'cibil score': 'credit',
            'cibil_score': 'credit',
            'member': 'name',
            'member name': 'name',
            'customer': 'name',
            'customer name': 'name',
            'borrower': 'name',
            'borrower name': 'name',
            'full name': 'name',
            'full_name': 'name',
        }
        renamed = {}
        existing_cols = set(df.columns)
        for col in df.columns:
            target = col_aliases.get(col)
            if target and target not in existing_cols and target not in renamed.values():
                renamed[col] = target
        if renamed:
            df = df.rename(columns=renamed)

        numeric_cols = ['income', 'loan', 'emi', 'tenure', 'ontime', 'delays', 'credit']
        missing_cols = [col for col in numeric_cols if col not in df.columns]
        if missing_cols:
            return jsonify(success=False, error=f"Missing required columns: {', '.join(missing_cols)}"), 400

        # Drop completely blank rows (e.g., trailing commas in CSV)
        df = df.dropna(how='all').copy()
        non_empty_mask = df[numeric_cols].apply(
            lambda col: col.map(lambda v: bool(str(v).strip()) and str(v).strip().lower() != 'nan')
        ).any(axis=1)
        df = df[non_empty_mask].copy()

        if df.empty:
            return jsonify(success=False, error="Uploaded file contains no data rows"), 400

        for col in numeric_cols:
            cleaned_col = (
                df[col].astype(str)
                .str.replace(r'(?i)(?:[₹$€£,\s\n]|\brs\.?|\binr\b)', '', regex=True)
            )
            df[col] = pd.to_numeric(cleaned_col, errors='coerce').fillna(0.0)

        if (df[numeric_cols] < 0).any().any():
            return jsonify(success=False, error="Uploaded financial values cannot be negative"), 400

        # Ensure JSON-safe records (no NaN/Infinity values that break browser res.json())
        df = df.replace([float('inf'), float('-inf')], 0.0)

        df['emi_income_ratio'] = df['emi'] / (df['income'] + 1)
        df['delay_ratio'] = df['delays'] / (df['ontime'] + df['delays'] + 1)
        
        features = ['income', 'loan', 'emi', 'tenure', 'ontime', 'delays', 'credit', 'emi_income_ratio', 'delay_ratio']
        probs = model.predict_proba(scaler.transform(df[features]))[:, 1]
        
        df['probability'] = probs
        df['suggestion'] = df.apply(generate_smart_suggestion, axis=1)
        
        e_mask, p_mask, d_mask = probs < 0.3, (probs >= 0.3) & (probs < 0.7), probs >= 0.7

        def df_to_safe_records(sub_df):
            clean = sub_df.astype(object).where(pd.notnull(sub_df), None)
            records = clean.to_dict(orient='records')
            for i, rec in enumerate(records):
                name_val = rec.get('name')
                if name_val is None or str(name_val).strip() == '' or str(name_val).strip().lower() == 'nan':
                    rec['name'] = f"Member {i + 1}"
            return records
        
        db = get_db()
        db.execute("INSERT INTO predictions (user_id, source, filename, high_risk_count, medium_risk_count, low_risk_count, total_count, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)", 
                   (session["user_id"], 'batch', file.filename, int(sum(d_mask)), int(sum(p_mask)), int(sum(e_mask)), len(df), datetime.now(pytz.UTC).strftime('%Y-%m-%d %H:%M:%S')))
        db.commit()
        
        return jsonify(
            success=True,
            total=len(df),
            low_risk=int(sum(e_mask)),
            medium_risk=int(sum(p_mask)),
            high_risk=int(sum(d_mask)),
            eligible_members=df_to_safe_records(df[e_mask]),
            pending_members=df_to_safe_records(df[p_mask]),
            declined_members=df_to_safe_records(df[d_mask])
        )
    except Exception as e:
        return jsonify(success=False, error=str(e)), 500

@app.route("/generate-member-pdf", methods=["POST"])
@login_required
def generate_member_pdf():
    try:
        raw_data = request.json
        if not raw_data:
            return jsonify(success=False, error="No data received"), 400

        data = {str(k).lower().strip(): v for k, v in raw_data.items()}

        def get_val(key, default=0.0):
            val = data.get(key, default)
            if val is None: return default
            try: 
                clean_str = str(val).replace('₹', '').replace(',', '').strip()
                return float(clean_str) if clean_str else default
            except: 
                return default

        income = get_val('income', 1.0)
        if income <= 0: income = 1.0
            
        loan = get_val('loan')
        emi = get_val('emi')
        tenure = get_val('tenure', 1.0)
        if tenure <= 0: tenure = 1.0
            
        ontime = get_val('ontime')
        delays = get_val('delays')
        credit = get_val('credit', 650.0)

        emi_income_ratio = emi / income
        delay_ratio = delays / (ontime + delays + 1)

        feature_order = ['income', 'loan', 'emi', 'tenure', 'ontime', 'delays', 'credit', 'emi_income_ratio', 'delay_ratio']
        input_df = pd.DataFrame([[
            income, loan, emi, tenure, ontime, delays, credit, emi_income_ratio, delay_ratio
        ]], columns=feature_order)

        scaled_input = scaler.transform(input_df)
        prob = float(model.predict_proba(scaled_input)[0][1])
        risk = classify_risk(prob)

        pdf_name = f"mbr_{session['user_id']}_{os.urandom(3).hex()}.pdf"
        report_path = os.path.join(REPORT_FOLDER, pdf_name)
        
        report_data = {
            'name': raw_data.get('name') or raw_data.get('Name') or "Member",
            'income': income, 'loan': loan, 'emi': emi, 
            'tenure': tenure, 'ontime': ontime, 'delays': delays, 'credit': credit
        }
        create_visual_report(report_data, prob, risk, report_path)
        return jsonify(success=True, report_url=pdf_name)

    except Exception as e:
        print(f"CRITICAL ERROR: {str(e)}") 
        return jsonify(success=False, error=str(e)), 500

@app.route("/api/download-detailed-pdf", methods=["POST"])
@login_required
def download_detailed_pdf():
    try:
        raw_data = request.json
        if not raw_data:
            return jsonify(success=False, error="No data received"), 400

        data = {str(k).lower().strip(): v for k, v in raw_data.items()}

        def get_val(key, default=0.0):
            val = data.get(key, default)
            if val is None:
                return default
            try:
                clean_str = str(val).replace('₹', '').replace(',', '').strip()
                return float(clean_str) if clean_str else default
            except:
                return default

        income = get_val('income', 1.0)
        if income <= 0:
            income = 1.0

        loan = get_val('loan')
        emi = get_val('emi')
        tenure = get_val('tenure', 1.0)
        if tenure <= 0:
            tenure = 1.0

        ontime = get_val('ontime')
        delays = get_val('delays')
        credit = get_val('credit', 650.0)

        emi_income_ratio = emi / income
        delay_ratio = delays / (ontime + delays + 1)

        feature_order = ['income', 'loan', 'emi', 'tenure', 'ontime', 'delays', 'credit', 'emi_income_ratio', 'delay_ratio']
        input_df = pd.DataFrame([[
            income, loan, emi, tenure, ontime, delays, credit, emi_income_ratio, delay_ratio
        ]], columns=feature_order)

        scaled_input = scaler.transform(input_df)
        prob = float(model.predict_proba(scaled_input)[0][1])
        risk = classify_risk(prob)

        pdf_name = f"mbr_{session['user_id']}_{os.urandom(3).hex()}.pdf"
        report_path = os.path.join(REPORT_FOLDER, pdf_name)

        report_data = {
            'name': raw_data.get('name') or raw_data.get('Name') or "Member",
            'income': income,
            'loan': loan,
            'emi': emi,
            'tenure': tenure,
            'ontime': ontime,
            'delays': delays,
            'credit': credit
        }

        create_visual_report(report_data, prob, risk, report_path)
        return send_file(report_path, as_attachment=True, download_name=pdf_name, mimetype='application/pdf')
    except Exception as e:
        print(f"CRITICAL DOWNLOAD ERROR: {str(e)}")
        return jsonify(success=False, error=str(e)), 500

@app.route("/generate-batch-master-pdf", methods=["POST"])
@app.route("/download-all-members-zip", methods=["POST"])
@login_required
def generate_batch_master_pdf():
    try:
        body = request.json or {}
        members = body.get("members", [])
        dataset_name = body.get("dataset_name", "Batch Upload")
        if not members:
            return jsonify(success=False, error="No members received")

        pdf_name = f"batch_master_{session['user_id']}_{os.urandom(3).hex()}.pdf"
        report_path = os.path.join(REPORT_FOLDER, pdf_name)

        if not os.path.exists(REPORT_FOLDER):
            os.makedirs(REPORT_FOLDER)

        compiled_data_list = []
        high_risk_count = 0
        medium_risk_count = 0
        low_risk_count = 0
        total_income = 0
        total_loan = 0
        total_emi = 0

        for index, raw_data in enumerate(members):
            data = {str(k).lower().strip(): v for k, v in raw_data.items()}

            def get_val(key, default=0.0):
                val = data.get(key, default)
                if val is None: return default
                try:
                    clean_str = str(val).replace('₹', '').replace(',', '').strip()
                    return float(clean_str) if clean_str else default
                except:
                    return default

            income = get_val("income", 1.0)
            if income <= 0: income = 1.0
            loan = get_val("loan")
            emi = get_val("emi")
            tenure = get_val("tenure", 1.0)
            if tenure <= 0: tenure = 1.0
            ontime = get_val("ontime")
            delays = get_val("delays")
            credit = get_val("credit", 650.0)

            total_income += income
            total_loan += loan
            total_emi += emi

            emi_ratio = emi / income
            delay_ratio = delays / (ontime + delays + 1)

            # Fixed: Standardized columns ordering match for strict ML pipeline schema validation
            feature_order = ['income', 'loan', 'emi', 'tenure', 'ontime', 'delays', 'credit', 'emi_income_ratio', 'delay_ratio']
            input_df = pd.DataFrame([[
                income, loan, emi, tenure, ontime, delays, credit, emi_ratio, delay_ratio
            ]], columns=feature_order)

            scaled_input = scaler.transform(input_df)
            prob = float(model.predict_proba(scaled_input)[0][1])
            risk = classify_risk(prob)

            if risk == "HIGH RISK":
                high_risk_count += 1
            elif risk == "MEDIUM RISK":
                medium_risk_count += 1
            elif risk == "LOW RISK":
                low_risk_count += 1

            compiled_data_list.append({
                "name": data.get("name") or f"Member {index+1}",
                "income": income, "loan": loan, "emi": emi,
                "tenure": tenure, "ontime": ontime, "delays": delays, 
                "credit": credit, "probability": prob, "risk": risk
            })

        master_summary_data = {
            "name": f"Batch Master Summary ({len(members)} Accounts Loaded)",
            "income": total_income / len(members),
            "loan": total_loan,
            "emi": total_emi,
            "tenure": int(len(members)),
            "ontime": int(low_risk_count),
            "delays": int(high_risk_count),
            "credit": 720.0,
            "suggestion": f"Total Profiles Scanned: {len(members)} accounts. Safe Clearances (Low Risk): {low_risk_count} | High Risk Halts: {high_risk_count}. Multi-page master database validation report built successfully."
        }

        # Create a detailed 3-page report PDF listing every member
        report_id = f"RID-{os.urandom(3).hex().upper()}"
        create_batch_report_pdf(compiled_data_list, report_path, dataset_name=dataset_name, report_id=report_id)

        db = get_db()
        db.execute("""
            INSERT INTO predictions (
                user_id, source, filename, high_risk_count, medium_risk_count,
                low_risk_count, total_count, income, risk, 
                probability, report_path, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            session["user_id"],
            'batch',
            f"Batch_Master_Summary_({len(members)}_Records).pdf", 
            high_risk_count, 
            medium_risk_count,
            low_risk_count, 
            len(members),
            total_income / len(members), 
            "BATCH OVERVIEW",
            0.0,
            pdf_name,
            datetime.now(pytz.UTC).strftime('%Y-%m-%d %H:%M:%S')
        ))
        db.commit()

        return jsonify(success=True, report_url=pdf_name)

    except Exception as e:
        print(f"MASTER REPORT BUILD CRASH LOG: {str(e)}")
        return jsonify(success=False, error=str(e)), 500

# --- 9. HISTORY & STATIC ASSETS ---

@app.route("/user/prediction-history")
@login_required
def history():
    db = get_db()
    rows = db.execute("""
        SELECT id, created_at, source, income, filename, risk,
               high_risk_count, medium_risk_count, low_risk_count, total_count,
               probability, report_path, loan, emi, tenure, ontime, delays, credit
        FROM predictions
        WHERE user_id=?
        ORDER BY created_at DESC
    """, (session["user_id"],)).fetchall()
    res = []
    for r in rows:
        source = r[2]
        is_batch = source != "manual"
        total = int(r[9] or 0)
        high = int(r[6] or 0)
        low = int(r[8] or 0)
        if r[7] is not None:
            medium = int(r[7])
        elif is_batch:
            medium = max(0, total - high - low)
        else:
            medium = 1 if (r[5] == "MEDIUM RISK") else 0
        res.append({
            "id": r[0],
            "type": source,
            "created_at": format_time(r[1]),
            "created_at_iso": r[1] or "",
            "income": float(r[3] or 0),
            "filename": r[4] or "N/A",
            "risk": r[5] or "N/A",
            "high": high,
            "medium": medium,
            "low": low,
            "total": total,
            "probability": float(r[10]) if r[10] is not None else 0.0,
            "report": r[11],
            "loan": float(r[12] or 0),
            "emi": float(r[13] or 0),
            "tenure": float(r[14] or 0),
            "ontime": float(r[15] or 0),
            "delays": float(r[16] or 0),
            "credit": float(r[17] or 0)
        })
    return jsonify(res)

@app.route("/download-report/<filename>")
@login_required
def download(filename):
    """Download a PDF report with automatic download headers."""
    try:
        file_path = os.path.join(REPORT_FOLDER, filename)
        if not os.path.exists(file_path):
            return jsonify(error="File not found"), 404
        
        # Use send_file with as_attachment=True for automatic browser downloads
        return send_file(
            file_path,
            mimetype='application/pdf',
            as_attachment=True,
            download_name=filename
        )
    except Exception as e:
        print(f"Download error: {e}")
        return jsonify(error="Failed to download report"), 500

@app.route("/user/delete-history", methods=["POST"])
@login_required
def delete_history():
    try:
        ids = request.json.get("ids", [])
        if not ids:
            return jsonify(success=False, error="No IDs provided"), 400
        if not isinstance(ids, list) or not all(isinstance(record_id, int) for record_id in ids):
            return jsonify(success=False, error="Invalid history record IDs"), 400

        db = get_db()
        # Only allow deletion of user's own records
        db.execute(
            f"DELETE FROM predictions WHERE user_id = ? AND id IN ({','.join('?' for _ in ids)})",
            [session["user_id"]] + ids
        )
        db.commit()
        return jsonify(success=True, message=f"Deleted {len(ids)} record(s)")
    except Exception as e:
        return jsonify(success=False, error=str(e)), 500

@app.route("/")
def index():
    if "user_id" in session:
        return redirect("/pages/dashboard.html")
    return redirect("/pages/login.html")

@app.route("/health")
def health():
    return jsonify(
        status="ok",
        database="initialized",
        model="loaded" if model is not None and scaler is not None else "unavailable"
    )

@app.route("/<path:path>", methods=["GET"])
def static_proxy(path):
    protected_pages = ["pages/dashboard.html", "pages/upload.html", "pages/predict.html", 
                       "pages/emi_history.html", "pages/admin.html", "pages/transparency.html",
                       "pages/analytics.html", "pages/settings.html"]
    
    if any(path.startswith(p) for p in protected_pages):
        if "user_id" not in session:
            return redirect("/pages/login.html")
    
    full_path = os.path.join(FRONTEND_DIR, path)
    if os.path.exists(full_path):
        return send_from_directory(FRONTEND_DIR, path)
    return redirect("/pages/login.html")

@app.errorhandler(500)
def handle_500(e):
    return jsonify(success=False, message="Internal server error. Please try again."), 500

@app.errorhandler(404)
def handle_404(e):
    if request.path.startswith('/api') or request.path in ['/login', '/register', '/logout', '/auth/check', '/predict', '/upload']:
        return jsonify(success=False, message="Endpoint not found"), 404
    return redirect("/pages/login.html")

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)