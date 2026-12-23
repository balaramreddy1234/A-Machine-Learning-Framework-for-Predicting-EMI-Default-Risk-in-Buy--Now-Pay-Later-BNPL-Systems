# 🏦 BNPL EMI Default Risk Assessment System

A web application that predicts EMI (Equated Monthly Installment) default risk with a Random Forest model. Built with Flask and vanilla JavaScript.

**Live Demo:** https://bnpl-emi-risk-assessment.onrender.com

---

## 📋 Features

- **Individual prediction:** enter EMI details and get a risk classification with a probability score
- **Batch analysis:** upload CSV/PDF files with up to 1,000 applicants
- **Risk categories:** Low (Eligible), Medium (Pending), High (Declined)
- **Explainability:** shows the factors behind each decision
- **Suggestions:** recommends ways to improve eligibility
- **PDF reports:** downloadable risk reports
- **History:** filter past assessments by status and date
- **Accounts:** registration, login and protected pages
- **Responsive UI:** works on desktop and mobile

---

## 📊 How It Works

```
Single input  or  CSV/PDF upload
        ↓
Validation + feature engineering
(EMI-to-income ratio, payment delay ratio)
        ↓
Random Forest model
        ↓
Risk probability (0-1)
        ↓
Low / Medium / High + suggestions + PDF report
```

## 📈 Model Performance

| Metric | Value |
|--------|-------|
| Model | Random Forest |
| Accuracy | ~87% |
| Precision | ~85% |
| Recall | ~89% |
| Training records | 1,000+ |
| Features | 9 (7 input + 2 engineered) |

---

## 🔧 Tech Stack

- **Backend:** Flask 2.3.2, Gunicorn 21.2.0, Flask-CORS 4.0.0
- **ML and data:** scikit-learn 1.3.0, Pandas 2.0.3, NumPy 1.24.3
- **Database:** SQLite
- **PDF:** ReportLab 4.0.5, PyPDF2
- **Frontend:** HTML, CSS (Grid and Flexbox), vanilla JavaScript
- **Hosting:** Render

---

## 🚀 Run Locally (Windows PowerShell)

Requires Python 3.11+ and pip. From the project root:

```powershell
cd backend
python -m venv .venv312          # first time only
.\.venv312\Scripts\Activate.ps1
pip install -r requirements.txt  # first time only
python app.py
```

Open http://127.0.0.1:5000 and register an account.

If PowerShell blocks activation, run this and activate again:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

For batch testing, use the CSV files in `dataset/`.

## ☁️ Deploy to Render

1. Push the project to GitHub.
2. On [Render](https://render.com), create a Web Service and connect the repository.
3. Set the commands:

   ```bash
   # Build
   pip install -r backend/requirements.txt

   # Start
   cd backend && gunicorn --bind 0.0.0.0:$PORT app:app
   ```

4. Set the environment variables `SECRET_KEY` (a strong random value) and `FLASK_DEBUG=False`.
5. Deploy.

> **Note:** Render's free tier does not keep local files across restarts or redeploys, so SQLite data, uploads and reports can be reset.

See [RENDER_QUICKSTART.md](RENDER_QUICKSTART.md) for details.

---

## 🎯 API Endpoints

Protected routes require login.

| Method | Endpoint | Purpose |
|--------|----------|---------|
| POST | `/register` | Create account |
| POST | `/login` | Log in |
| GET | `/logout` | Clear session |
| GET | `/auth/check` | Check login status |
| GET | `/user/profile` | Get user info |
| POST | `/user/update` | Update profile |
| POST | `/user/change-password` | Change password |
| POST | `/predict` | Single prediction |
| POST | `/upload` | Batch analysis |
| GET | `/user/prediction-history` | View history |
| POST | `/user/delete-history` | Delete predictions |
| POST | `/generate-member-pdf` | Generate report |
| GET | `/download-report/<filename>` | Download PDF |
| POST | `/user/feedback` | Submit feedback |

---

## 🔒 Security

- Passwords hashed with `werkzeug.security`
- Password rule: at least 8 characters, including 4 letters, 2 numbers and 2 special characters
- HTTPOnly, SameSite session cookies with 24-hour expiry
- Login required on protected routes
- Input validation on endpoints and restricted CORS

This is a demo project. Do not enter real personal or financial data.

---

## 📁 Project Structure

```
bnpl-risk-prediction-final/
├── backend/
│   ├── app.py
│   ├── config.py
│   ├── requirements.txt
│   ├── database/      # connection, init, schema
│   ├── ml/            # training, preprocessing, prediction, evaluation
│   ├── models/        # saved model and scaler
│   ├── utils/         # risk score, PDF generator, validators
│   ├── uploads/
│   ├── reports/
│   └── tests/
├── frontend/          # index.html, pages/, css/, js/, assets/
├── dataset/           # raw, cleaned and feature-engineered data
├── docs/
└── deployment/
```

## 📄 License

Proprietary. All rights reserved.
