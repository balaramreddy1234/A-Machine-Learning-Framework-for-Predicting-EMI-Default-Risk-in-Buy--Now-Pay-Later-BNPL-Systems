# BNPL EMI Risk Prediction System

An end-to-end web application that estimates EMI default risk for Buy Now, Pay Later (BNPL) customers. The Flask backend provides authentication, prediction APIs, SQLite persistence, PDF reports, and batch CSV/PDF processing. The frontend is built with HTML, CSS, and vanilla JavaScript.

The application uses a trained Random Forest classifier and StandardScaler bundle stored in `backend/models/`.

## Features

- User registration and login with password hashing and 24-hour Flask sessions
- Single-customer risk prediction
- CSV and PDF batch uploads
- Low, medium, and high risk classification
- Individual probability scores and financial recommendations
- Individual and batch PDF reports
- Prediction history and profile management
- Profile photo upload and theme preference
- Feedback collection
- Protected frontend pages and API routes
- SQLite database initialization and migration on startup
- Health endpoint for deployment checks

## Risk Classification

The model's base probability is mapped to one of three categories:

| Probability | Risk category |
|---|---|
| 70% or higher | `HIGH RISK` |
| 30% to below 70% | `MEDIUM RISK` |
| Below 30% | `LOW RISK` |

The prediction route also applies two additional rule-based overrides:

- EMI greater than 60% of income and credit score below 600
- No on-time payments and six or more delays

## Machine Learning Inputs

The application expects these customer fields:

- `income`
- `loan`
- `emi`
- `tenure`
- `ontime`
- `delays`
- `credit`

It derives two additional features before inference:

- `emi_income_ratio = emi / income`
- `delay_ratio = delays / (ontime + delays)`

The model feature order is defined in `backend/models/feature_columns.json`.

## Project Structure

```text
bnpl-risk-prediction-final/
├── backend/
│   ├── app.py                  # Flask app and API routes
│   ├── config.py               # Upload, report, and database paths
│   ├── requirements.txt        # Python dependencies
│   ├── database/
│   │   ├── bnpl.db             # SQLite database
│   │   ├── db_connection.py
│   │   ├── init_db.py
│   │   └── schema.sql
│   ├── ml/
│   │   ├── train_model.py
│   │   ├── predict.py
│   │   ├── evaluate_model.py
│   │   ├── data_preprocessing.py
│   │   ├── feature_engineering.py
│   │   └── explain_prediction.py
│   ├── models/
│   │   ├── random_forest_model.pkl
│   │   ├── scaler.pkl
│   │   ├── feature_columns.json
│   │   └── model_metadata.json
│   ├── utils/
│   │   ├── pdf_generator.py
│   │   ├── pdf_extractor.py
│   │   ├── risk_score.py
│   │   └── validators.py
│   └── tests/
├── frontend/
│   ├── css/
│   ├── js/
│   └── pages/
├── dataset/
│   └── feature_engineered.csv
├── Procfile
└── runtime.txt
```

## Local Setup

### Prerequisites

- Python 3.10
- pip
- A browser

### 1. Create and activate a virtual environment

PowerShell:

```powershell
cd "C:\Users\BALU\OneDrive\Desktop\Documents\bnpl-risk-prediction-final"
cd backend
.\.venv312\Scripts\Activate.ps1
python app.py


```

If PowerShell policy blocks activation:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv312\Scripts\Activate.ps1
```

### 2. Install dependencies

```powershell
python -m pip install --upgrade pip
python -m pip install -r backend\requirements.txt
```

### 3. Start the server

Run the application from the project root:

```powershell
python backend\app.py
```

The app initializes its database and then serves at:

- Application: `http://127.0.0.1:5000`
- Health check: `http://127.0.0.1:5000/health`

Create an account through the registration page rather than relying on a preconfigured test account.

## Running Tests

From the project root:

```powershell
python -m pip install pytest
python -m pytest backend\tests
```

The test suite covers frontend redirects, registration/login, prediction input, and prediction utilities.

## Using the Application

1. Open `/pages/register.html` or use the registration form.
2. Sign in.
3. Enter income, loan, EMI, tenure, on-time payment count, delay count, and credit score.
4. Review the risk category, probability, PDF report, and recommendation.
5. Upload a CSV or supported PDF for batch processing.
6. Open prediction history or analytics from the dashboard.

## API Overview

All prediction and account-management endpoints require an authenticated session unless the route is explicitly public.

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/health` | Health and model status |
| `GET` | `/auth/check` | Current login state |
| `POST` | `/register` | Register a user |
| `POST` | `/login` | Start a session |
| `GET` or `POST` | `/logout` | End a session |
| `GET` | `/user/profile` | Get profile information |
| `POST` | `/user/update` | Update profile fields |
| `PUT`/`POST`/`PATCH` | `/api/change-password` | Change password |
| `PUT`/`POST`/`PATCH` | `/api/profile` | Update or patch profile |
| `POST` | `/predict` | Predict a single applicant |
| `POST` | `/upload` | Upload and analyze a batch file |
| `POST` | `/generate-member-pdf` | Generate an individual report |
| `POST` | `/generate-batch-master-pdf` | Generate a batch summary report |
| `POST` | `/download-all-members-zip` | Download batch reports as ZIP |
| `GET` | `/user/prediction-history` | Fetch prediction history |
| `POST` | `/user/delete-history` | Delete history records |
| `POST` | `/user/feedback` | Submit feedback |
| `GET` | `/download-report/<filename>` | Download a report |

### Example Prediction Request

```json
{
  "income": 40000,
  "loan": 15000,
  "emi": 2500,
  "tenure": 6,
  "ontime": 5,
  "delays": 1,
  "credit": 720
}
```

Send this JSON to `POST /predict` with the session cookie received after login.

## Batch Upload Requirements

CSV and PDF uploads are supported by the backend. CSV files should contain:

- `income`
- `loan`
- `emi`
- `tenure`
- `ontime`
- `delays`
- `credit`

Uploaded files are limited to 16 MB. The batch route validates required values and skips or reports invalid records according to its processing logic.

## Database

The application uses SQLite at:

```text
backend/database/bnpl.db
```

Database tables include users, predictions, EMI transactions, CSV uploads, and batch prediction items. The startup process creates missing tables and attempts compatible column migrations automatically.

## Production Deployment

The repository includes a Gunicorn Procfile:

```text
web: gunicorn backend.app:app
```

The pinned runtime is `python-3.10.12`.

Example production settings:

```bash
pip install -r backend/requirements.txt
gunicorn --bind 0.0.0.0:$PORT backend.app:app
```

Set `SESSION_KEY` to a strong, unique random value in the deployment environment:

```text
SESSION_KEY=<long-random-secret>
```

Because SQLite writes to a local filesystem, use persistent storage or migrate to a managed database for deployments that require durable data across restarts or multiple instances.

## Retraining the Model

The training workflow is in `backend/ml/train_model.py`. The feature-engineered dataset is located in `dataset/feature_engineered.csv`.

Before deploying a retrained model, verify that:

- the saved artifact is `backend/models/random_forest_model.pkl`
- `backend/models/scaler.pkl` matches the training pipeline
- `backend/models/feature_columns.json` contains the same nine-feature order
- `backend/models/model_metadata.json` reflects the retraining run

Model performance should be evaluated on held-out data before production use. The versioned metadata in this repository currently has null metric fields.

## Technology Stack

- Flask 3.1
- Flask-CORS
- Gunicorn
- SQLite
- scikit-learn
- pandas and NumPy
- joblib
- ReportLab, PyPDF2, and pdfplumber
- HTML, CSS, and JavaScript

## Notes

- This project is a decision-support prototype, not a guarantee or replacement for regulated credit review.
- Generated reports and uploads are stored in `backend/reports/` and `backend/uploads/`.
- The live deployment URL is not guaranteed to remain available if the host instance is restarted or the database storage is reset.
