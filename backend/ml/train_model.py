import joblib
import json
import os
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score

from data_preprocessing import preprocess_data
from feature_engineering import engineer_features

# Paths
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_DIR = os.path.join(BASE_DIR, "models")

# Load & prepare data
df = preprocess_data()
df = engineer_features(df)

X = df.drop("default", axis=1)
y = df["default"]

feature_columns = list(X.columns)

# Scale
scaler = StandardScaler()
X_scaled = scaler.fit_transform(X)

# Split
X_train, X_test, y_train, y_test = train_test_split(
    X_scaled, y, test_size=0.2, random_state=42
)

# Train Random Forest
model = RandomForestClassifier(
    n_estimators=100,
    random_state=42
)
model.fit(X_train, y_train)

# Evaluate model on test split
predictions = model.predict(X_test)
probabilities = model.predict_proba(X_test)[:, 1]

importance_pairs = sorted(
    zip(feature_columns, model.feature_importances_),
    key=lambda x: x[1],
    reverse=True
)
feature_importances = [
    {"feature": feature, "importance": float(importance)}
    for feature, importance in importance_pairs
]

metrics = {
    "model_type": "RandomForestClassifier",
    "accuracy": float(accuracy_score(y_test, predictions)),
    "precision": float(precision_score(y_test, predictions, zero_division=0)),
    "recall": float(recall_score(y_test, predictions, zero_division=0)),
    "f1": float(f1_score(y_test, predictions, zero_division=0)),
    "auc": float(roc_auc_score(y_test, probabilities)),
    "feature_importances": feature_importances
}

# Save model artifacts
joblib.dump(model, os.path.join(MODEL_DIR, "random_forest_model.pkl"))
joblib.dump(scaler, os.path.join(MODEL_DIR, "scaler.pkl"))
with open(os.path.join(MODEL_DIR, "feature_columns.json"), "w", encoding="utf-8") as f:
    json.dump(feature_columns, f)
with open(os.path.join(MODEL_DIR, "model_metadata.json"), "w", encoding="utf-8") as f:
    json.dump(metrics, f, indent=2)

print("✅ Model training completed successfully")
print(json.dumps(metrics, indent=2))
