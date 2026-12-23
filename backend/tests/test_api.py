import uuid

from app import app


def test_root_redirects_anonymous_visitors_to_login():
    response = app.test_client().get("/")

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/pages/login.html")


def test_root_redirects_authenticated_visitors_to_dashboard():
    client = app.test_client()
    with client.session_transaction() as user_session:
        user_session["user_id"] = 1

    response = client.get("/")

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/pages/dashboard.html")


def test_registration_starts_a_dashboard_session():
    client = app.test_client()
    response = client.post("/register", json={
        "name": "New Dashboard User",
        "email": f"dashboard-{uuid.uuid4().hex}@example.com",
        "password": "Test1234!"
    })

    assert response.status_code == 200
    assert response.json.get("success") is True
    assert client.get("/auth/check").json.get("logged_in") is True
    assert client.get("/").headers["Location"].endswith("/pages/dashboard.html")


def test_predict_api():
    client = app.test_client()

    # Create a temporary test user and log in for authenticated endpoint access.
    test_email = f"testuser-{uuid.uuid4().hex}@example.com"
    test_password = "Test1234!"

    client.post("/register", json={
        "name": "Test User",
        "email": test_email,
        "password": test_password
    })

    login_response = client.post("/login", json={
        "email": test_email,
        "password": test_password
    })
    assert login_response.status_code == 200
    assert login_response.json.get("success") is True

    response = client.post("/predict", json={
        "income": 40000,
        "loan": 15000,
        "emi": 2500,
        "tenure": 6,
        "ontime": 5,
        "delays": 1,
        "credit": 720
    })

    assert response.status_code == 200
    assert response.json.get("success") is True
    assert response.json.get("risk") in ["HIGH RISK", "LOW RISK"]
