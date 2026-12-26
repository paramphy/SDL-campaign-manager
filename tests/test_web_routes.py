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


def test_create_conflict_preserves_preexisting_unregistered_folder(tmp_path, monkeypatch):
    import sqlite3
    from app import main

    storage = tmp_path / "campaigns"
    storage.mkdir()
    campaign_name = "Cu-S_SULF_20261225T084500Z"
    existing = storage / campaign_name
    existing.mkdir()
    sentinel = existing / "experimental-results.csv"
    sentinel.write_text("valuable data", encoding="utf-8")

    database = tmp_path / "campaigns.db"
    with sqlite3.connect(database) as connection:
        connection.execute("""CREATE TABLE campaigns(
            campaign_id TEXT PRIMARY KEY, campaign_name TEXT NOT NULL, owner TEXT NOT NULL,
            created_at TEXT NOT NULL, updated_at TEXT NOT NULL, latest_version INTEGER NOT NULL,
            storage_path TEXT NOT NULL)""")
        connection.execute("""CREATE TABLE versions(
            id INTEGER PRIMARY KEY AUTOINCREMENT, campaign_id TEXT NOT NULL,
            version INTEGER NOT NULL, created_at TEXT NOT NULL, editor TEXT NOT NULL,
            yaml_path TEXT NOT NULL, UNIQUE(campaign_id, version))""")

    monkeypatch.setattr(main, "STORAGE", str(storage))
    monkeypatch.setattr(main, "DB", str(database))
    client = TestClient(app)
    login = client.post("/login", data={
        "username": "SDL", "password": os.environ["SDL_PASSWORD"]
    })
    assert login.status_code == 303

    fields = [
        ("campaign_id", "test-campaign"),
        ("campaign_created_at", "2026-12-25T08:45:00Z"),
        ("researcher", "Test researcher"),
        ("elements", "Cu"),
        ("deposition_enabled", "on"),
        ("processing_enabled", "on"),
        ("processing_methods", "Sulfurization"),
        ("number_of_experiments", "3"),
        ("sampling_method", "latin_hypercube"),
    ]
    fixed_parameters = {
        "stoichiometry_Cu": "1.0", "thickness_AD": "100",
        "pressure_mTorr": "5", "rate_%": "80",
        "gas_pressure_hPa": "1.0", "ramp_C_per_min": "10",
        "temperature_c": "500", "duration_min": "30",
        "cooling_rate_c_per_min": "5", "quench_at_percent": "90",
    }
    for key, value in fixed_parameters.items():
        fields.extend([(f"vary_{key}", "fixed"), (f"{key}_value", value)])

    response = client.post("/campaigns/new", data=fields)
    assert response.status_code == 200
    assert "already exists" in response.text
    assert sentinel.read_text(encoding="utf-8") == "valuable data"
