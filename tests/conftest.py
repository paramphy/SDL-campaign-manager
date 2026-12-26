"""Safe test-only credentials for importing the application module."""
import os

os.environ.setdefault("SDL_PASSWORD", "test-only-password-12345")
os.environ.setdefault("SDL_SESSION_SECRET", "test-only-session-secret-12345678901234567890")
