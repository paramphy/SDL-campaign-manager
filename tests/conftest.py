"""Safe test-only credentials and permissive synthetic limits."""
import os

os.environ.setdefault("SDL_PASSWORD", "test-only-password-12345")
os.environ.setdefault("SDL_SESSION_SECRET", "test-only-session-secret-12345678901234567890")

# Import only after test credentials are configured, then use explicitly
# synthetic limits so configuration-validation tests remain independent of
# real laboratory operating envelopes.
from app.main import OPTIONS

limits = OPTIONS.setdefault("parameter_limits", {})
limits["stoichiometry_default"] = {"min": 0.000001, "max": 1_000_000.0}
for key in list(limits):
    if key.startswith("stoichiometry_"):
        limits[key] = {"min": 0.000001, "max": 1_000_000.0}
for parameter in (
    "thickness_AD", "pressure_mTorr", "rate_%", "gas_pressure_hPa",
    "ramp_C_per_min", "temperature_c", "duration_min",
    "cooling_rate_c_per_min", "quench_at_percent",
):
    limits[parameter] = {"min": 0.000001, "max": 1_000_000.0}
