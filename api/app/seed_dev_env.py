"""Settings and guards used only by the DEV seed scripts (seed_dev*.py). Never shipped on main."""
import os
import sys

from app.environment import app_env


def dev_password() -> str:
    return os.environ.get("DEV_PASSWORD", "dev-password-123")  # development only


def require_development(script_name: str) -> None:
    """Exit with a message unless APP_ENV=development. Dev seed scripts call this first."""
    if app_env() != "development":
        sys.exit(f"{script_name} runs only when APP_ENV=development")
