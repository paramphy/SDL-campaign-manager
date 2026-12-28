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
    from app import main
    main._LOGIN_FAILURES.clear()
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

def test_plot_generation_shares_local_plotly_bundle(tmp_path):
    from app.experiment_generation import generate_experiments
    master = {
        "campaign": {"id": "plot-bundle", "name": "plot-bundle", "process_code": "ASDEP"},
        "materials": {"elements": ["Cu"]},
        "experiment_design": {
            "sampling_method": "latin_hypercube",
            "parameters": {
                "thickness_AD": {"vary": True, "lower": 80, "upper": 120},
                "pressure_mTorr": {"vary": True, "lower": 2, "upper": 10},
            },
        },
        "synthesis": {
            "deposition": {"enabled": True, "setpoints": {"combi": True}},
            "post_processing": {"enabled": False},
        },
    }
    generate_experiments(master, tmp_path, n_samples=3, seed=1)
    plots = tmp_path / "analysis" / "plots"
    assert (plots / "plotly.min.js").is_file()
    html = (plots / "thickness_AD.html").read_text(encoding="utf-8")
    assert "plotly.min.js" in html

def test_backup_share_failure_does_not_raise(tmp_path, monkeypatch):
    from app import main

    blocked_parent = tmp_path / "not-a-directory"
    blocked_parent.write_text("file", encoding="utf-8")
    monkeypatch.setitem(main.CFG, "database_backup_path", str(blocked_parent / "backup.db"))
    # Backup is best-effort: an unavailable share must not undo a saved campaign.
    main.backup_database()
