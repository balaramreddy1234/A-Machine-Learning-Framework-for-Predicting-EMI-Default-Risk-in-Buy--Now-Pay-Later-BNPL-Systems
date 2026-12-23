# BNPL Risk Prediction Project - Complete Interview Master Report

**Analysis status:** Verified from the actual project source files and local database. No project files were modified.

**Important verification note:** The README contains aspirational and deployment claims that are not all present in the code or local artifacts. This report prioritizes executable code and actual files.

---

# PART 1: PROJECT OVERVIEW

## Project name
BNPL EMI Default Risk Assessment System.

## Problem statement
The application estimates whether a BNPL applicant is likely to default based on income, loan amount, monthly EMI, tenure, on-time payments, delays, and credit score. It returns a low, medium, or high-risk classification and a probability.

## Why this project is needed
A BNPL lender must make faster screening decisions without manually evaluating every financial profile. The project combines a random forest model with rule-based override conditions and PDF reporting to create a usable prototype of that decision process.

## Objectives
1. Accept individual financial and repayment information.
2. Engineer EMI-to-income and delay-ratio features.
3. Load a serialized random forest and scaler.
4. Return a risk category and default probability.
5. Store manual and batch assessment summaries.
6. Generate individual and batch PDF reports.
7. Provide user login, profile, theme, and history features.
8. Support CSV and first-page table extraction from PDF batch uploads.

## Real-world applications
- BNPL eligibility support.
- EMI repayment-risk screening.
- Batch customer portfolio review.
- Internal credit-operations reporting.
- Candidate and borrower self-assessment prototypes.

This is a decision-support project. It is not verified as a production credit-decision system.

## Target users
- BNPL operations staff.
- Fintech application reviewers.
- Registered end users completing risk assessments.
- Developers maintaining a prototype.
- Recruiters and interviewers evaluating project quality.

## Main features actually implemented
- Account registration and login.
- Flask session authentication.
- Profile editing and profile images.
- Password changes and password-strength checks.
- Individual risk prediction.
- CSV/PDF batch processing.
- Low, medium, and high-risk categories.
- Smart text suggestions.
- Individual, detailed, and batch PDF reports.
- Prediction history.
- Bulk deletion of prediction records.
- Dashboard metrics.
- Multiple visual themes.
- Health endpoint.
- Protected static pages.

## What makes this project different from an ordinary beginner project
- It integrates a real backend, SQLite storage, frontend JavaScript, model artifacts, and PDF generation.
- It includes batch and individual ML workflows.
- It has history, profile, theme, report, and upload features in addition to a basic predictor.
- It provides explainability artifacts and feature contributions in PDF reports.

The same areas also show prototype-level weaknesses: model metrics are missing, live database migration is inconsistent, and important security controls are absent.

---

# PART 2: TECHNOLOGY STACK

## Programming languages
- **Python:** Flask application, ML training, preprocessing, database logic, report generation.
- **JavaScript:** Browser interactions, API calls, forms, dashboard, upload, history, and theme behavior.
- **HTML and CSS:** Pages and responsive UI.
- **SQL:** SQLite schema and queries.

## Frontend
- **Vanilla HTML/CSS/JavaScript:** No React or Vue implementation exists. The README's "React-style vanilla JS" description does not mean React is used.
- **CSS Grid and Flexbox:** Used in the page layouts.
- **Fetch API:** Used for backend requests.
- **localStorage and cookies:** Theme persistence.
- **FileReader/FormData:** CSV/PDF selection and profile image uploads.

## Backend framework
- **Flask 3.1.0:** [backend/app.py](backend/app.py) creates the app, routes, session handling, database integration, and static serving.
- **Werkzeug 3.1.3:** Password hashing and secure profile filenames.
- **Flask-CORS 6.0.2:** Cross-origin support with credentials.
- **Gunicorn 21.2.0:** Production WSGI server configured in `Procfile`.

## Machine learning
- **scikit-learn 1.7.1:** Random forest classifier, scaler, split, and metrics.
- **Pandas 2.2.3:** Dataset and DataFrame handling.
- **NumPy 2.2.4:** Numeric arrays through scikit-learn/Pandas.
- **joblib 1.5.1:** Serializes and loads model and scaler artifacts.
- **SciPy 1.15.3:** Installed dependency supporting numerical ML operations.

## PDF libraries
- **ReportLab 4.4.9:** PDFs and table/graph layouts.
- **Matplotlib 3.10.1:** Risk chart images for PDF reports.
- **pdfplumber 0.11.9:** Extracts a first-page PDF table for batch upload.
- **PyPDF2 3.0.1:** Text extraction in `pdf_extractor.py`, not the primary `/upload` implementation.

## Database
- **SQLite3:** Local runtime database [backend/database/bnpl.db](backend/database/bnpl.db).
- **psycopg2-binary 2.9.10:** Optional PostgreSQL-style `DATABASE_URL` support in [backend/database/db_connection.py](backend/database/db_connection.py). It is not implemented as a complete PostgreSQL schema migration path.

## APIs
The project uses internal REST-style JSON endpoints. No third-party API is used by the implemented runtime.

## Authentication
- Flask signed session cookies.
- Werkzeug password hash/check helpers.
- `@login_required` decorator for protected routes.
- Password-strength rules.

## Deployment
- Gunicorn via `Procfile`.
- Render-oriented documentation and environment variables.
- `runtime.txt` requests Python 3.10.12, while README says Python 3.11+.
- Local filesystem paths for uploads and reports.

## Other dependencies
- `pytz` for India time formatting.
- `requests` is listed but no meaningful runtime dependency was found in the main source.
- `setuptools` and `wheel` are packaging dependencies.

---

# PART 3: COMPLETE PROJECT ARCHITECTURE

## Overall architecture
```mermaid
flowchart LR
    U[Browser] --> P[HTML/CSS/JavaScript]
    P -->|Fetch JSON or multipart| F[Flask app.py]
    F --> A[Authentication/session]
    F --> V[Input validation]
    F --> ML[StandardScaler + RandomForest]
    F --> DB[(SQLite bnpl.db)]
    F --> PDF[ReportLab/PDF]
    PDF --> R[backend/reports]
    F -->|JSON/static/PDF| P
```

The frontend and backend are served by the same Flask application. The static proxy serves files from [frontend/](frontend/) to the browser.

## Startup flow
1. `app.py` calculates `BASE_DIR`.
2. `config.py` defines upload, report, and database paths.
3. Flask initializes the app and session settings.
4. `init_database()` creates the live users and predictions tables.
5. `apply_migrations()` attempts to add feedback and optional columns.
6. Profile and report directories are created.
7. The random forest and scaler are loaded through `joblib`.
8. Routes and static serving are registered.
9. Gunicorn or `python app.py` starts the server.

## Request lifecycle
### Individual prediction
1. `predict.js` validates every field.
2. Browser sends `POST /predict` as JSON.
3. Flask extracts and floats seven numeric inputs.
4. It checks negative values, income > 0, tenure > 0, and model availability.
5. It adds `emi_income_ratio` and `delay_ratio`.
6. It orders nine features.
7. The scaler transforms input and the model predicts class one probability.
8. `classify_risk()` applies 30% and 70% thresholds.
9. Two additional rules can force HIGH RISK.
10. A PDF is generated.
11. Prediction values are inserted into SQLite.
12. JSON includes risk, probability, PDF name, and suggestion.

### Batch prediction
1. `upload.js` creates multipart `FormData`.
2. `/upload` reads CSV or PDF.
3. Required columns are validated.
4. Values are normalized and converted to numeric.
5. Two ratios are calculated.
6. The model produces probabilities.
7. The file is divided into <30%, 30–70%, and >=70% categories.
8. A batch summary row is inserted.
9. Categorized records are returned to the browser.

## Database communication
`get_db()` stores a SQLite connection in Flask's `g`. It closes the connection after request teardown. SQL is executed through parameterized statements in most routes. Optional `DATABASE_URL` switches to PostgreSQL, but the SQL dialect and migration implementation are SQLite-oriented and not a complete PostgreSQL adapter.

## Major folders and files

| Path | Purpose |
|---|---|
| [backend/app.py](backend/app.py) | Main Flask application and all implemented API routes |
| [backend/config.py](backend/config.py) | Folder and database path configuration |
| [backend/database/](backend/database/) | SQLite connection, initialization, schema, and migration helper |
| [backend/ml/](backend/ml/) | Training, preprocessing, feature engineering, prediction, evaluation |
| [backend/models/](backend/models/) | Serialized model and scaler, feature list, metadata |
| [backend/utils/](backend/utils/) | Risk thresholds, PDF generation, validators, logging, extraction |
| [backend/tests/](backend/tests/) | Flask, prediction, and upload validation tests |
| [backend/uploads/](backend/uploads/) | Profile image storage |
| [backend/reports/](backend/reports/) | Generated PDF reports |
| [frontend/pages/](frontend/pages/) | Login, register, dashboard, prediction, upload, history, transparency, admin |
| [frontend/js/](frontend/js/) | Browser behavior and API integration |
| [frontend/css/](frontend/css/) | Page styling |
| [dataset/](dataset/) | Raw, cleaned, and feature-engineered CSV files |

---

# PART 4: COMPLETE CODE EXPLANATION

## [backend/app.py](backend/app.py)
- **Purpose:** Central application and API implementation.
- **Core functions:** `format_time`, `generate_smart_suggestion`, `allowed_file`, `normalize_text`, `is_valid_email`, `validate_password_strength`, `build_profile_response`, `login_required`.
- **Startup:** Initializes database, applies migrations, creates folders, and loads model artifacts.
- **Interactions:** Calls DB helpers, ML artifact variables, risk classification, and PDF utilities.
- **Major route families:** authentication, profile, prediction, batch upload, reports, history, static pages, health.
- **Notable behavior:** Broad `except Exception` paths return user-facing JSON while some log raw server errors.

## Authentication routes
- `/register`: validates name, email, and password; hashes password; creates session.
- `/login`: lowercases email and checks hashed password; accepts a plaintext fallback for older records.
- `/logout`: clears the Flask session.
- `/auth/check`: reports session and profile theme.

## Profile routes
- `/api/profile`: GET profile, POST/PUT/PATCH update.
- `/api/change-password`: verifies current password and replaces it.
- `/api/user/theme`: stores the theme in the user row.
- `/uploads/profile/<filename>`: serves protected profile files.

## Prediction routes
- `/predict`: manual prediction, PDF, and history insert.
- `/upload`: CSV/PDF batch prediction and summary insert.
- `/generate-member-pdf` and `/api/download-detailed-pdf`: produce an individual PDF.
- `/generate-batch-master-pdf` and `/download-all-members-zip`: both map to the batch master PDF route. They do not implement ZIP download.

## History routes
- `/user/prediction-history`: returns the current user's prediction records.
- `/download-report/<filename>`: sends a report from the local report folder.
- `/user/delete-history`: deletes only the current user's selected IDs.

## Static routes
- `/`: redirects anonymous users to login and authenticated users to dashboard.
- `/health`: reports app, database initialization, and model status.
- `/<path:path>`: serves frontend static files and protects selected pages.

## [backend/config.py](backend/config.py)
Defines absolute upload, report, database, and database-directory paths. It also reads `SESSION_KEY`, but `app.py` independently defines a different fallback secret key.

## [backend/database/db_connection.py](backend/database/db_connection.py)
Provides SQLite connection fallback and optional PostgreSQL via `DATABASE_URL`.

## [backend/database/init_db.py](backend/database/init_db.py)
Creates `users` and a unified `predictions` table. It does not execute [schema.sql](backend/database/schema.sql) in normal startup.

## [backend/database/schema.sql](backend/database/schema.sql)
Documents users, predictions, EMI transactions, CSV uploads, batch items, and foreign keys. The live SQLite database does not contain the EMI/CSV/batch tables.

## [backend/database/fix_db.py](backend/database/fix_db.py)
Attempts to add prediction columns, but its `DB_PATH` calculation appears incorrect: it adds `database/database/bnpl.db` relative to the script directory. It is not called by `app.py`.

## [backend/ml/train_model.py](backend/ml/train_model.py)
- Loads `feature_engineered.csv`.
- Preprocesses and engineers features.
- Removes `default` to create X.
- Applies `StandardScaler`.
- Splits 80/20 with `random_state=42`.
- Creates 100-tree `RandomForestClassifier`.
- Trains and calculates accuracy, precision, recall, F1, AUC, and feature importance.
- Writes model, scaler, feature list, and metrics JSON.

## [backend/ml/data_preprocessing.py](backend/ml/data_preprocessing.py)
Reads `feature_engineered.csv`, removes duplicate rows, and fills missing values with zero.

## [backend/ml/feature_engineering.py](backend/ml/feature_engineering.py)
Adds EMI/income ratio and delay ratio.

## [backend/ml/predict.py](backend/ml/predict.py)
Loads model artifacts and provides `predict_risk(input_dict)`. It differs from `app.py` in risk wording and has no application of additional rule overrides.

## [backend/ml/evaluate_model.py](backend/ml/evaluate_model.py)
Loads artifacts and prints accuracy and confusion matrix over the full training dataset. It does not evaluate only the test split.

## [backend/ml/explain_prediction.py](backend/ml/explain_prediction.py)
Prints global feature importances. It does not provide per-person counterfactual or SHAP explanation.

## [backend/utils/risk_score.py](backend/utils/risk_score.py)
Maps probability to LOW (<0.30), MEDIUM (0.30–<0.70), and HIGH (>=0.70).

## [backend/utils/pdf_generator.py](backend/utils/pdf_generator.py)
Creates visual/member reports, batch reports, charts, fonts, report headers, footers, and model metric sections.

## [backend/utils/validators.py](backend/utils/validators.py)
Contains `validate_csv()` for seven required feature columns.

## [backend/utils/fairness_checks.py](backend/utils/fairness_checks.py)
Counts total and high-risk predictions, but this is not a demographic or fairness analysis.

## [backend/utils/pdf_extractor.py](backend/utils/pdf_extractor.py)
Attempts text extraction and generic CSV parsing. The actual upload route instead uses `pdfplumber` directly.

## [backend/utils/logger.py](backend/utils/logger.py)
Writes timestamped messages to `logs.txt`, but no main route imports or uses it.

## Frontend JavaScript
- `auth.js`: login/register validation and session checks.
- `dashboard.js`: summary metrics, profile, password, and modal controls.
- `predict.js`: manual prediction form and PDF link.
- `upload.js`: file selection, drag/drop, CSV/PDF results, drill-down modal, and master report.
- `prediction_history.js`: history rendering and bulk deletion.
- `emi_history.js`: inline history behavior.
- `theme.js`: local theme and backend theme synchronization.
- `report.js` and `transparency.js`: inspect embedded page logic as needed; no standalone API integrations were found.
- `admin.js`: currently only logs that the admin dashboard loaded.

---

# PART 5: MACHINE LEARNING / AI EXPLANATION

## Dataset source
The source is local CSV data, not a named public dataset or external API. The feature-engineered file is the data used by the training script.

## Verified dataset structure
- `raw_bnpl_data.csv`: empty and unreadable as of analysis.
- `cleaned_bnpl_data.csv`: empty and unreadable as of analysis.
- `feature_engineered.csv`: 5 records and 8 columns: `income`, `loan`, `emi`, `tenure`, `ontime`, `delays`, `credit`, `default`.
- After feature engineering, training contains 9 input features, because two engineered ratios are added.

## Preprocessing
`preprocess_data()`:
- Reads [dataset/feature_engineered.csv](dataset/feature_engineered.csv).
- Removes duplicate rows.
- Fills missing values with zero.

It does not perform outlier removal, categorical encoding, credit-score validation, or time-based split.

## Feature engineering
- `emi_income_ratio = emi / (income + 1)`.
- `delay_ratio = delays / (ontime + delays + 1)`.

For manual prediction, `app.py` uses `emi / income` and `delays / (ontime + delays)` with safe denominators. Batch upload uses `emi / (income + 1)` and `delays / (ontime + delays + 1)`, matching the training script.

## Training process
- X = all 9 input columns.
- y = `default`.
- `StandardScaler` fitted on X.
- 80/20 train/test split.
- `RandomForestClassifier(n_estimators=100, random_state=42)`.

## Hyperparameters verified
- `n_estimators`: 100.
- `random_state`: 42.
- test size: 20%.
- All other hyperparameters are scikit-learn defaults.

## Algorithm choice
Random forest was chosen as a non-linear ensemble that can mix income, loan, EMI, payment, credit, and ratio features. It can provide probability and feature importance. The project does not document why another model was not selected through a benchmark.

## Training leakage risk
The scaler is fit before the split in `train_model.py`. With 5 records, this is data leakage: test information is included in the scaler fit. [backend/ml/evaluate_model.py](backend/ml/evaluate_model.py) then scales and evaluates all records, also not a true held-out test.

## Metrics
The training script calculates accuracy, precision, recall, F1, AUC, and feature importances. However, [backend/models/model_metadata.json](backend/models/model_metadata.json) contains null values, and no confusion matrix is stored. Therefore, no credible numeric accuracy/precision/recall/F1/AUC/confusion matrix can be reported.

The README numbers around 87% accuracy are not verified by the current data or metadata.

## Serialization
- `random_forest_model.pkl`
- `scaler.pkl`
- `feature_columns.json`
- `model_metadata.json`

The model and scaler are reloaded at Flask startup and when CLI prediction scripts run.

## Prediction pipeline
Raw inputs -> DataFrame -> ratio features -> feature-column ordering -> StandardScaler -> `predict_proba(...)[1]` -> threshold classification -> rule overrides -> PDF and database.

## Limitations
- Only 5 records in the usable feature CSV.
- Raw and cleaned datasets are empty.
- Metadata metrics are null.
- Random split is unsuitable for chronological or financial fraud-style data.
- No cross-validation or independent holdout.
- No missing-data strategy beyond fill-with-zero.
- No real data validation in training.
- Default probability is not calibrated or externally validated.
- Rule overrides can contradict model output.
- Feature importance is global, not a user explanation.
- No model monitoring, drift detection, versioning, or retraining endpoint.

---

# PART 6: DATABASE ANALYSIS

## Database technology
Local SQLite database [backend/database/bnpl.db](backend/database/bnpl.db). PostgreSQL support exists only through `DATABASE_URL` in `db_connection.py`.

## Live tables
The live database contains:
- `users`: 15 rows
- `predictions`: 42 rows
- `feedback`: 0 rows

There are no live `emi_transactions`, `csv_uploads`, or `batch_prediction_items` tables, despite [schema.sql](backend/database/schema.sql).

## Users table
- `id`: primary key.
- `name`, `full_name`, `email`, `password`.
- Profile fields: age, address, mobile, profile_photo, profile_image.
- Login/theme fields: last_login, theme_preference.
- Timestamps: created_at, updated_at.
- Email is unique in the live schema.

## Predictions table
- `id`: primary key.
- `user_id`: not constrained in the live observed table output.
- `source`: manual or batch.
- Manual fields: income, loan, EMI, tenure, ontime, delays, credit, risk, probability.
- Batch fields: filename, high_risk_count, low_risk_count, total_count.
- `report_path`.
- `created_at`.

## ER diagram
```mermaid
erDiagram
    USERS ||--o{ PREDICTIONS : creates
    USERS {
        int id PK
        text name
        text full_name
        text email UK
        text password
        int age
        text address
        text mobile
        text profile_photo
        text profile_image
        timestamp last_login
        timestamp created_at
        timestamp updated_at
        text theme_preference
    }
    PREDICTIONS {
        int id PK
        int user_id FK
        text source
        real income
        real loan
        real emi
        real tenure
        real ontime
        real delays
        real credit
        text risk
        real probability
        text filename
        integer high_risk_count
        integer low_risk_count
        integer total_count
        text report_path
        timestamp created_at
    }
```

## CRUD
- **Create:** registration, manual/batch predictions, feedback table creation.
- **Read:** profile, history, auth check.
- **Update:** profile, theme, password.
- **Delete:** history IDs.

Feedback endpoint and feedback table are not clearly wired to a frontend form.

## Storage and retrieval
SQLite rows are returned by parameterized SQL. Flask rows use `sqlite3.Row` so some routes convert them to dictionaries or indexed values.

## Database security
User inputs are generally parameterized. Secrets are not encrypted at rest, database-level encryption is absent, and password hashes are separate from plaintext.

## Validation
Registration and profile routes perform field validation. Numeric prediction validation exists. The database itself has minimal constraints beyond types, not-null fields, and email uniqueness.

---

# PART 7: BACKEND AND API ANALYSIS

## Authentication
| Endpoint | Method | Authentication | Purpose |
|---|---:|---|---|
| `/auth/check` | GET | Optional | Check session and theme |
| `/register` | POST | Public | Create account |
| `/login` | POST | Public | Create session |
| `/logout` | GET/POST | Public | Clear session |

## Profile
| Endpoint | Method | Purpose |
|---|---:|---|
| `/api/profile` | GET | Get current profile |
| `/api/profile` | POST/PUT/PATCH | Update profile and optional image |
| `/user/profile` | GET | Alias for profile API |
| `/user/update` | POST | Alias for profile update |
| `/api/user/theme` | POST/PUT | Store theme |
| `/api/change-password` | POST/PUT/PATCH | Change password |
| `/uploads/profile/<filename>` | GET | Serve profile image |

## Prediction and reports
| Endpoint | Method | Purpose |
|---|---:|---|
| `/predict` | POST | Manual prediction |
| `/upload` | POST | Batch CSV/PDF upload |
| `/generate-member-pdf` | POST | Return member PDF filename |
| `/api/download-detailed-pdf` | POST | Send member PDF directly |
| `/generate-batch-master-pdf` | POST | Create master batch PDF |
| `/download-all-members-zip` | POST | Alias to master PDF route, not ZIP |
| `/download-report/<filename>` | GET | Download report |

## History
| Endpoint | Method | Purpose |
|---|---:|---|
| `/user/prediction-history` | GET | User records |
| `/user/delete-history` | POST | Delete selected IDs |

## System
| Endpoint | Method | Purpose |
|---|---:|---|
| `/` | GET | Login/dashboard redirect |
| `/health` | GET | Status JSON |
| `/<path:path>` | GET | Static frontend serving |

## Request and response formats
- Login/register/predict: JSON.
- Profile update/password/theme: JSON or multipart/form.
- Upload: `multipart/form-data`.
- PDF APIs: JSON or direct PDF.
- History: JSON array.

## Error handling
JSON 400/401/404/500/503 responses are used for many endpoints. There is no centralized validation schema or API response model. Exceptions often expose `str(e)` to the user in profile/PDF routes.

## Session management
Permanent sessions last 24 hours. Cookie is HTTPOnly and SameSite=Lax. There is no Secure cookie setting. The app has a default secret key fallback, and [backend/config.py](backend/config.py) and `app.py` use different fallback values.

---

# PART 8: FRONTEND ANALYSIS

## Major pages
- `login.html`: login form and session redirect.
- `register.html`: registration form and live password rules.
- `dashboard.html`: profile, summary metrics, recent activity, themes, support modal.
- `predict.html`: individual financial input and report download.
- `upload.html`: CSV/PDF batch upload and categorized cards.
- `emi_history.html`: prediction history and bulk deletion.
- `transparency.html`: model/transparency information page.
- `admin.html`: labeled admin page, but no implemented admin authorization or admin API.

## Components
The UI uses plain HTML sections, modals, tables, cards, theme menus, profile dropdowns, forms, and buttons.

## JavaScript functionality
- Fetch-based API calls.
- Loading states and inline errors.
- Password strength and confirmation.
- Profile image preview.
- Theme local persistence.
- Batch filters/search.
- Member drill-down modals.
- Report download and bulk delete.

## Validation
Frontend validation exists for login, registration, password change, profile fields, required prediction fields, and 2 MB profile images. It should be treated only as UX validation because backend checks remain authoritative.

## UI workflow
Login -> dashboard -> choose manual prediction or batch upload -> view risk -> download PDF -> history/dashboard summary.

---

# PART 9: SECURITY ANALYSIS

| Area | Classification | Evidence |
|---|---|---|
| Password hashing | Implemented | `generate_password_hash` and `check_password_hash` |
| Legacy plaintext fallback | Weakness | Login/change-password accept a plaintext password match for old records |
| Authentication | Partially implemented | Session cookie and login_required |
| Authorization | Partially implemented | Routes check user_id and history deletion is user-scoped |
| Admin authorization | Missing | `admin.html` has no role or admin route |
| SQL injection prevention | Mostly implemented | Parameterized SQL in current routes |
| XSS protection | Partially implemented | Dashboard escapes summary text, but upload and prediction code build innerHTML from server data |
| CSRF protection | Missing | No Flask-WTF or CSRF token |
| Rate limiting | Missing | No Flask-Limiter or custom throttling |
| File upload validation | Partially implemented | Extension and size checks for images; batch route checks only filename suffix |
| PDF filename protection | Implemented | Report names use random tokens |
| Session security | Partially implemented | HTTPOnly/SameSite, 24-hour life; no Secure flag or CSRF |
| Sensitive information | Weak | Default secret fallback and plaintext legacy password support |
| CORS | Implemented partly | CORS enabled with credentials, no strict origin allowlist |
| Security headers | Missing | No explicit CSP, HSTS, X-Frame-Options in app |
| HTTPS | Deployment-dependent | Render can provide HTTPS; app code does not enforce it |
| Database encryption | Missing | SQLite file is not encrypted |

---

# PART 10: TESTING AND PERFORMANCE

## Existing tests
- `test_api.py`: root redirect, registration session, and authenticated prediction.
- `test_prediction.py`: standalone `predict_risk()` shape and probability range.
- `test_upload.py`: required CSV columns.
- `conftest.py`: adds backend to Python path.

## Test gaps
No login-failure test, profile test, image-upload test, delete-authorization test, PDF test, CSRF test, or real model evaluation test.

`test_api.py` asserts risk belongs to only high or low, although implementation can return medium for manual predictions. The test may pass for its specific input, but this is inconsistent.

## Test execution
Attempted with:
- System Python: `pytest` unavailable.
- `backend/.venv312`: `pytest` unavailable.
- `backend/venv`: `pytest` unavailable.

Therefore, test results are unverifiable in this environment.

## Performance bottlenecks
- PDF creation blocks request handling.
- Batch predictions calculate each result at once with no queue.
- SQLite is unsuitable for high-write concurrent workload.
- Report and upload files use the local filesystem.
- Model is loaded once, but there is no caching beyond process memory.
- No pagination on history.
- Loading all history for dashboard summary happens in the browser.

## Scalability
Single Flask/Gunicorn process deployment can handle a small prototype. Horizontal scale requires persistent shared PostgreSQL and shared/object file storage.

## Reliability
Startup catches model/database exceptions but may continue with model None or partial database. PDFs can fail after model success. Local reports and uploads do not survive ephemeral deployment reliably.

## Known weaknesses
- 5-row usable training dataset.
- Empty raw/cleaned CSV.
- Null model metrics.
- Live DB differs from full schema SQL.
- Duplicate route names and alias endpoints.
- No maximum batch row limit even though README mentions 1,000.
- PDF upload only reads first page table.
- Plaintext legacy password fallback.
- Missing CSRF/rate limiting.
- `fix_db.py` path bug.
- `pdf_extractor.py` and `logger.py` are not connected.

---

# PART 11: PROJECT STRENGTHS AND WEAKNESSES

## Strongest features
- Complete visible end-to-end workflow.
- Real model integration and artifact loading.
- Batch and individual predictions.
- PDF reporting.
- History and profile CRUD.
- Session authentication.
- Machine-learning feature engineering.
- Deployed-style structure.

## Weakest features
- Dataset quality and model metrics.
- Security controls.
- Database migration consistency.
- Test coverage.
- Error handling and concurrency.
- Persistent cloud storage.
- Model monitoring and validation.

## What is impressive
- It goes beyond an isolated notebook.
- It connects Flask, ML, database, frontend, and reports.
- It includes user account and history management.
- It presents feature importance and probability in reports.

## What is basic
- Vanilla frontend state management.
- SQLite for storage.
- 100-tree default random forest.
- Static risk thresholds.
- Simple PDF report logic.

## Missing industry-level features
- Immutable audit log.
- Role-based authorization.
- API schema and validation library.
- Migration framework.
- CI/CD tests.
- Model registry and monitoring.
- Fairness and bias review.
- Encryption and secret management.
- Real dataset provenance.
- Load balancing and queue for batch processing.

## Technical risks
- False credit decisions based on an invalid 5-row model.
- Profile PII exposure in database/report files.
- Session hijacking risk if cookies are not Secure and CSRF is absent.
- XSS from reflected uploaded names or values.
- Report/download path traversal should be further hardened.
- SQLite lock/contention.

## Improvements before interviews
1. Replace demo dataset with a credible dataset and document provenance.
2. Retrain and store real metrics/confusion matrix.
3. Fit scaler only on training data.
4. Remove plaintext fallback.
5. Use environment-only secret keys.
6. Add CSRF protection and rate limiting.
7. Add strict origin allowlist.
8. Add role-aware admin authorization.
9. Align live database and schema SQL.
10. Add batch size limits and MIME validation.
11. Add database migrations and PostgreSQL support.
12. Add real tests and run them.

---

# PART 12: INTERVIEW EXPLANATION

## 30-second introduction
"I built a BNPL EMI default-risk web application using Flask, SQLite, JavaScript, and scikit-learn. It registers and authenticates users, accepts individual or batch financial data, applies feature engineering and a Random Forest model, displays a probability and risk category, stores history, and generates PDF reports."

## 1-minute explanation
"The project has a Flask backend and a vanilla HTML, CSS, and JavaScript frontend. Users register or log in, and protected routes use Flask sessions. For an individual prediction, the backend collects income, loan, EMI, tenure, payment history, and credit score, creates EMI-to-income and delay ratios, scales them, and sends them to a serialized Random Forest model. The model probability is mapped to low, medium, or high risk. The application saves the result and generates a PDF. For batch analysis, it accepts CSV or a first-page table in PDF format, processes all records, categorizes them, and creates a master report."

## 3-minute detailed explanation
"The app starts with `app.py`, which initializes SQLite and loads the scaler and model. `init_db.py` creates users and predictions. A browser call goes through `login_required` where protected. The manual `/predict` route validates JSON and numeric values, calculates ratios, orders the nine model columns, uses `StandardScaler`, and invokes `predict_proba`. `risk_score.py` uses a 30% and 70% threshold. Additional high-risk rules check extremely high EMI burden with low credit or no on-time payments with at least six delays. It then creates a PDF and inserts a row in SQLite.

"The batch `/upload` route reads CSV or extracts a PDF table with pdfplumber, validates the seven required columns, calculates ratios, and predicts every row. It returns eligible, pending, and declined arrays and inserts a batch summary. The frontend uses Fetch API and displays search/filterable cards and tables. History is user-scoped and can be deleted in bulk.

"The ML pipeline reads `feature_engineered.csv`, removes duplicates and fills missing values, trains a 100-tree random forest with a random 80/20 split, and serializes artifacts. The current data is too small and the saved metadata has null metrics, so I do not claim verified production accuracy."

## Non-technical HR
"The project helps an organization make a faster first-level review of BNPL applications. It collects financial information, checks repayment risk, and gives a clear low, medium, or high-risk result with a downloadable explanation. It also keeps users and past assessments separate. It is a prototype that demonstrates backend, frontend, database, and AI integration."

## Technical interviewer
"It is a Flask monolith with a vanilla-JavaScript browser client and SQLite persistence. The inference path is joblib-loaded StandardScaler plus RandomForestClassifier. Feature engineering uses EMI-to-income and delay ratios. The API validates and normalizes input, persists manual/batch summaries, and generates ReportLab/PDF output. The dataset and evaluation artifacts are currently incomplete, so interview claims should focus on the implemented architecture and clearly disclose model limitations."

## Complete workflow
`Browser -> Flask static route -> login/register -> session -> dashboard -> manual or batch input -> validation -> feature engineering -> scaling -> model probability -> threshold/rule -> PDF generation -> SQLite persistence -> history/download`.

---

# PART 13: PROJECT-BASED INTERVIEW QUESTIONS

## Project fundamentals
1. **What does this project do?** It predicts BNPL EMI default risk and generates reports.
2. **Who is the target user?** Registered BNPL operations/users and prototype evaluators.
3. **Why is this useful?** It provides a first-level automated credit-risk support workflow.
4. **Is it a production credit system?** No, the dataset and metrics are not production-validated.
5. **What is the output?** A risk label, probability, suggestion, and optional PDF.
6. **What frontend framework is used?** None; it uses vanilla HTML, CSS, and JavaScript.
7. **What backend framework is used?** Flask.
8. **What database is used?** SQLite locally.
9. **What ML model is used?** RandomForestClassifier.
10. **What are the nine model features?** Seven inputs plus EMI/income and delay ratios.

## Architecture
11. **How does frontend communicate with backend?** Fetch API sends JSON or multipart FormData.
12. **How is Flask started?** `python app.py` locally or Gunicorn in production.
13. **How are static files served?** `static_proxy` sends from `frontend/`.
14. **How are protected pages protected?** Server session check and static route redirect.
15. **How is database connection lifecycle managed?** Flask `g` and teardown close.
16. **How are model artifacts loaded?** `joblib.load()` at startup.
17. **How is a PDF linked to a prediction?** The generated filename is stored and returned.
18. **What is the manual workflow?** JSON `/predict` to model to database to PDF.
19. **What is the batch workflow?** Upload to DataFrame to model to categories to summary.
20. **What happens at startup?** DB init, migrations, folder creation, model loading.

## Programming
21. **Which language does the backend use?** Python.
22. **Which language processes browser events?** JavaScript.
23. **How are times stored?** UTC strings for predictions and India time for display.
24. **How is text normalized?** Trim for strings and lower-case email.
25. **How are numeric inputs converted?** `float()` or `pd.to_numeric`.
26. **How are report names made unique?** Prefix plus random bytes converted to hex.
27. **How are profile names displayed?** `full_name`, then `name`, then email/session fallback.
28. **How are uploaded values sanitized?** File names use `secure_filename`.
29. **How are pages protected?** Session presence plus login redirect.
30. **How are broad errors handled?** JSON 500 responses and generic handlers.

## Backend
31. **What decorator protects routes?** `login_required`.
32. **What does `/auth/check` return?** Session status, username, and theme.
33. **How does registration prevent duplicates?** Case-insensitive email lookup and unique SQL column.
34. **How does login find users?** Lower-cased email match.
35. **How does password change verify identity?** It checks current password in the session.
36. **What happens if model loading fails?** App continues, routes return 503.
37. **How is 16 MB upload enforced?** Flask `MAX_CONTENT_LENGTH`.
38. **How is user history scoped?** SQL includes `user_id`.
39. **How are PDF downloads secured?** Login required and local report folder lookup.
40. **What health fields are returned?** Status, database initialization text, and model state.

## Frontend
41. **How does login handle invalid input?** Inline field errors and server messages.
42. **How is password strength shown?** Requirement rows and strength text.
43. **How does upload select files?** File input and drag/drop.
44. **How are batch categories shown?** Eligible, pending, and declined cards.
45. **How is profile photo previewed?** `FileReader`.
46. **How are recent assessments summarized?** History totals in `fetchDashboardSummary`.
47. **How are history deletions confirmed?** Browser confirmation and bulk DELETE API.
48. **How is theme persisted?** localStorage, cookie, and database.
49. **How are admin users recognized?** They are not; no role system exists.
50. **How is report download initiated?** Anchor to `/download-report/<filename>`.

## Database
51. **What is the live users primary key?** `users.id`.
52. **What joins users and predictions?** `predictions.user_id` is conceptually linked to `users.id`.
53. **What is the live prediction count?** 42 rows at verification.
54. **What is the live user count?** 15 rows at verification.
55. **What tables are missing from live SQLite?** EMI, CSV upload, and batch item tables.
56. **How are SQL values bound?** `?` placeholders.
57. **How are database connections closed?** `close_db` teardown.
58. **What optional database is supported?** PostgreSQL via `DATABASE_URL`.
59. **What feedback is implemented?** A live table exists but no route is visible.
60. **How is profile data updated?** Parameterized UPDATE statements.

## Machine learning
61. **What is the target variable?** `default`.
62. **What is class one probability used for?** Default/high-risk probability.
63. **What preprocessing fills missing values?** Zero.
64. **What duplicate handling exists?** Duplicate rows are dropped.
65. **What is EMI-income ratio?** EMI divided by income plus one in training.
66. **What is delay ratio?** Delays divided by total payments plus one in training.
67. **What scaler is used?** `StandardScaler`.
68. **What split is used?** 80% train and 20% test.
69. **What random seed is used?** 42.
70. **How many trees?** 100.

## Algorithms
71. **Why Random Forest?** It handles non-linear interactions and provides probabilities.
72. **Why StandardScaler?** It standardizes features for consistent model input, though tree models do not strictly require scaling.
73. **Why `predict_proba`?** It gives a probability instead of only a class.
74. **Why 0.30 threshold?** Implemented business threshold; not evidence-validated.
75. **Why 0.70 threshold?** Implemented high-risk threshold.
76. **What override forces high risk?** High EMI ratio plus credit below 600 or no on-time payments and 6+ delays.
77. **What data did the actual scaler see?** No documentation of real real-world fit distribution.
78. **What is data leakage here?** Scaler fit before split and full-data evaluation.
79. **What is a feature importance?** A model-level estimate of column contribution.
80. **What explainability does it have?** Global feature importance and rule/suggestion text.

## Security
81. **How are passwords stored?** As Werkzeug hashes.
82. **What session cookie protection exists?** HTTPOnly and Lax.
83. **What is missing in session security?** Secure flag in app config and CSRF.
84. **How are SQL values protected?** Parameter binding.
85. **How are profile file names protected?** `secure_filename` and generated UUID-like names.
86. **How are profile uploads size limited?** 2 MB.
87. **How are batch uploads limited?** Flask total request limit, but no explicit row limit.
88. **How is XSS limited?** Limited dashboard escaping; server HTML is not a templating sanitizer everywhere.
89. **Is CSRF implemented?** No.
90. **Is rate limiting implemented?** No.

## Testing
91. **What API tests exist?** Redirect, registration, and prediction.
92. **What model test exists?** Probability/risk shape.
93. **What upload test exists?** Required column validation.
94. **What test is missing?** Database integration for all routes.
95. **What test is missing for security?** Authorization, CSRF, and XSS.
96. **What test could catch PDF bugs?** End-to-end report file creation.
97. **What test could catch data leakage?** Pipeline split before scaler fit.
98. **What test could catch batch bugs?** Invalid/mixed numeric data and empty files.
99. **What test runner is present?** pytest-style tests, but pytest was unavailable.
100. **What should CI run?** pytest plus model metrics validation and migrations.

## Challenges
101. **What was a major PDF challenge?** Combining tables, charts, fonts, and dynamic pages.
102. **What is a batch challenge?** Normalizing columns and PDF table extraction.
103. **What is a model challenge?** Tiny and empty datasets.
104. **What is a security challenge?** Adding sessions and uploads safely.
105. **What is a database challenge?** Schema drift and migrations.
106. **What is a deployment challenge?** Persistent uploads and reports on ephemeral hosts.
107. **What is a frontend challenge?** Synchronizing batch records across modals/PDF.
108. **What is a concurrency challenge?** SQLite and shared file writes.
109. **What is an explainability challenge?** Translating probability and global importance into usable advice.
110. **What is a data challenge?** Verifying the default target.

## Future improvements
111. **What database migration should be used?** Flask-Migrate/Alembic or explicit versioned SQL.
112. **How should batch jobs be handled?** Queue, background worker, and job status.
113. **How should reports be stored?** Object storage such as S3.
114. **How should model metrics be fixed?** Stratified split, cross-validation, and independent test set.
115. **How should fairness be checked?** Demographic group metrics and disparity checks.
116. **How should API errors improve?** Shared error schema and logging ID.
117. **How should authentication improve?** Secure secret, Secure cookie, CSRF, MFA option, password reset.
118. **How should authorization improve?** Roles and per-record ownership.
119. **How should the frontend improve?** Components/state library or an SPA framework.
120. **How should deployment improve?** Managed PostgreSQL, CI, secret manager, and monitoring.

---

# PART 14: TECHNICAL CROSS-QUESTIONING

## Why did you choose this algorithm?
The source chooses Random Forest because it can model non-linear relationships among the financial variables and output probabilities. It was not benchmarked against other candidates in the available script, so don't claim it is empirically proven to be the best.

## Why did you choose this database?
SQLite was chosen for a simple local prototype and deployment setup. It needs fewer services but has weaker concurrency and scaling. PostgreSQL support is optional, not fully production-migrated.

## What happens if the model fails?
`app.py` sets `model` or `scaler` to None and returns HTTP 503 for prediction routes. Startup also prints an error. `/health` reports unavailable.

## How do you handle invalid inputs?
Manual routes reject missing fields, negative values, zero income, zero tenure, invalid JSON, and unavailable model. Batch routes reject missing required columns, empty files, negative values, and unsupported formats. PDF/profile routes have additional defaults or extension checks.

## What happens if multiple users access the system?
Flask sessions separate users. History and delete operations filter by `session["user_id"]`. SQLite allows limited concurrent reads/writes but could lock or struggle under many writes.

## How do you prevent data leakage?
The current implementation does not fully prevent it. Scaler fitting occurs before the split and evaluation scripts scale all records. A correct implementation should split raw data first, fit preprocessing only on training data, and evaluate only on a final holdout.

## What happens if the database becomes unavailable?
The startup init is caught and printed. Request routes call `get_db()`, and a database failure may become a 500 response. There is no retry, transaction queue, fallback database, or user-visible maintenance page.

## What happens if a PDF report fails?
Some routes catch the exception and return 500 JSON. The manual prediction may fail before inserting the history row because PDF generation occurs before DB insert.

## How are batch PDFs generated?
`/generate-batch-master-pdf` re-predicts the browser-provided member records, builds a ReportLab table, inserts a batch summary, and returns a filename.

## Can a user delete another user's history?
The route requires a login and includes `user_id` in the DELETE statement, so the implemented query is intended to protect cross-user deletion.

## Can a user access another user's report by guessing a filename?
The route only requires a login and does not verify that the report belongs to the session user, so ownership is not enforced for direct download.

## How do you handle uploaded PDF data?
The route opens only the first PDF page and extracts a table. It is not OCR and may fail on image-only PDFs or different layouts.

## What happens if a CSV contains extra columns?
Extra columns are allowed. Required numeric columns must exist.

## What happens if a required value is text?
Batch route coercion converts invalid numeric text to zero. This can produce misleading predictions.

## How is the 100% probability meaning explained?
It is `predict_proba(...)[1]`, the model-estimated probability of class 1. In this dataset, class 1 is assumed to be default because the target column is named `default`.

## How is medium risk used?
Probabilities >=30% and <70% get medium. The batch upload groups 30–70% pending, but manual risk can return medium as well.

## What would you change first?
Replace the dataset, correct preprocessing, create a leak-free split, retrain and publish metrics, then add authorization, CSRF, secret management, migrations, tests, and persistent storage.

---

# PART 15: RESUME AND PLACEMENT PREPARATION

## Best truthful project title
"End-to-End BNPL EMI Risk Prediction Web Application"

## Resume bullet options
- Built a Flask and SQLite BNPL risk application with session authentication, profile management, prediction history, and CSV/PDF batch processing.
- Integrated a serialized scikit-learn Random Forest pipeline with StandardScaler and engineered EMI-to-income/delay-ratio features for real-time risk classification.
- Developed responsive vanilla JavaScript UI workflows and ReportLab PDF reports for individual and batch credit-risk assessments.
- Implemented protected REST-style endpoints, password hashing, parameterized database queries, and 24-hour Flask sessions.

Only keep bullets 2 and 4 if you explain the current model limitations truthfully.

## Technologies you can confidently mention
- Python
- Flask
- SQLite
- scikit-learn
- Pandas
- NumPy
- joblib
- JavaScript
- HTML/CSS
- ReportLab
- pdfplumber
- Gunicorn

## Technologies not to claim without implementation
- React
- PostgreSQL as fully implemented
- AWS S3
- rate limiting
- CSRF protection
- OAuth
- JWT
- Kubernetes/Docker
- Redis
- NLP
- deep learning
- SHAP
- 1,000 verified records
- 87% verified accuracy
- HIPAA/GDPR compliance

## Project evaluation
**6.5/10** for a fresher portfolio as currently implemented.

Increase to 8/10 by correcting the tiny dataset and model metrics, fixing security gaps, improving tests and migrations, and documenting deployment accurately.

## Fresher suitability
Suitable for fresher software-developer or ML-engineer portfolio discussion because it demonstrates several full-stack areas. It is not yet suitable to present as a scientifically or production-validated ML system.

## Interview-safe closing statement
"The project is a complete end-to-end prototype, but I would describe it as under-validation rather than production-ready. The architecture and integration are implemented; the next engineering priority is a credible dataset, leak-free training, measured metrics, and industry-level security."
