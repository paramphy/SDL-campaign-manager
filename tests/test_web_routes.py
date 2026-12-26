import os

os.environ.setdefault("SDL_PASSWORD", "test-only-password-12345")
os.environ.setdefault("SDL_SESSION_SECRET", "test-only-session-secret-12345678901234567890")

from fastapi.testclient import TestClient

from app.main import app


def test_dashboard_requires_authentication():
    response = TestClient(app).get("/", follow_redirects=False)
    assert response.status_code == 303
    assert response.headers["location"] == "/login"


def test_login_attempts_are_throttled():
    client = TestClient(app)
    for _ in range(5):
        response = client.post("/login", data={"username": "SDL", "password": "wrong"})
        assert response.status_code == 401
    response = client.post("/login", data={"username": "SDL", "password": "wrong"})
    assert response.status_code == 429

def test_campaign_edit_routes_are_removed():
    client = TestClient(app)
    response = client.get("/campaigns/example/edit", follow_redirects=False)
    assert response.status_code == 404
