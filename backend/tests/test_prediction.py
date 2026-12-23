from ml.predict import predict_risk

def test_predict():
    sample = {
        "income": 30000,
        "loan": 20000,
        "emi": 3500,
        "tenure": 8,
        "ontime": 3,
        "delays": 4,
        "credit": 610
    }

    risk, probability = predict_risk(sample)
    assert risk in ["High Risk", "Low Risk"]
    assert 0.0 <= probability <= 1.0
