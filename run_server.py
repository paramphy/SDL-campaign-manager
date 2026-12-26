"""Launch Uvicorn using the deployment's app_config.yaml settings."""
from pathlib import Path

import yaml
import uvicorn

BASE = Path(__file__).resolve().parent
config_path = BASE / "config" / "app_config.yaml"
local_config_path = BASE / "config" / "app_config.local.yaml"
config = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
if local_config_path.exists():
    config.update(yaml.safe_load(local_config_path.read_text(encoding="utf-8")) or {})

uvicorn.run(
    "app.main:app",
    host=str(config.get("host", "127.0.0.1")),
    port=int(config.get("port", 8001)),
    reload=False,
)
