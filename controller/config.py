import os
import sys
import json
import tkinter as tk
from tkinter import simpledialog, messagebox

_HOME = os.path.expanduser("~")
_CONFIG_DIR = os.path.join(_HOME, ".wallpaper_controller")
os.makedirs(_CONFIG_DIR, exist_ok=True)

TOKEN_FILE = os.path.join(_CONFIG_DIR, "local_config.json")


def _bundled_token_file() -> str:
    """Return path to the gitignored local_config.json (source or PyInstaller bundle)."""
    base_dir = getattr(sys, "_MEIPASS", None)
    if base_dir:
        return os.path.join(base_dir, "controller", "local_config.json")
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "local_config.json")


def _read_token_file(path: str) -> tuple[str, bool]:
    """Read (token, is_override) from a JSON config file, or ('', False) if unavailable."""
    if not os.path.exists(path):
        return "", False
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        token = str(data.get("token", "")).strip()
        return token, bool(data.get("override", False))
    except Exception:
        return "", False


def save_github_token(token: str, *, override: bool = False) -> str:
    """Persist a cleaned PAT to the user's local config and update GITHUB_TOKEN."""
    global GITHUB_TOKEN
    clean_token = token.strip()
    payload: dict[str, object] = {"token": clean_token}
    if override:
        payload["override"] = True
    with open(TOKEN_FILE, "w", encoding="utf-8") as f:
        json.dump(payload, f)
    GITHUB_TOKEN = clean_token
    return clean_token


def prompt_for_token(parent=None) -> str | None:
    """Prompt graphically for a GitHub PAT; returns stripped token or None if cancelled."""
    owns_root = parent is None
    if owns_root:
        root = tk.Tk()
        root.withdraw()
        dialog_parent = root
    else:
        root = None
        dialog_parent = parent

    try:
        token = simpledialog.askstring(
            "GitHub Authentication",
            "Enter your GitHub Personal Access Token (PAT):",
            show="*",
            parent=dialog_parent,
        )
    finally:
        if root is not None:
            root.destroy()

    if not token or not token.strip():
        return None
    return token.strip()


def load_github_token():
    # 1. Explicit environment variable override
    env_token = os.getenv("WFM_GITHUB_TOKEN", "").strip()
    if env_token:
        return env_token

    # 2. User-overridden local config (set via Change PAT)
    user_token, is_override = _read_token_file(TOKEN_FILE)
    if user_token and is_override:
        return user_token

    # 3. Bundled/project gitignored controller/local_config.json
    bundled_token, _ = _read_token_file(_bundled_token_file())
    if bundled_token:
        return bundled_token

    # 4. Legacy user local config fallback
    if user_token:
        return user_token

    # 5. Graphical prompt if no token exists anywhere
    clean_token = prompt_for_token()
    if not clean_token:
        messagebox.showerror("Access Denied", "A valid GitHub Token is required to run the Wallpaper Fleet Controller.")
        sys.exit(1)

    try:
        save_github_token(clean_token)
        messagebox.showinfo("Setup Complete", "Token saved successfully. Launching controller...")
    except Exception as e:
        messagebox.showerror("Storage Error", f"Could not save local config: {e}")

    return clean_token


# --- FIXED EXPORTS ---
# These variable names now perfectly match what github_api.py and main.py are looking for.

GITHUB_OWNER = "Mommymartha"
GITHUB_REPO = "wallpaper-hub"
GITHUB_BRANCH = "main"

# Assign the dynamically loaded token to the correct variable name
GITHUB_TOKEN = load_github_token()

# Paths inside the GitHub repository
WALLPAPER_PATH_IN_REPO = "wallpaper.jpg"
CONFIG_JSON_PATH_IN_REPO = "config.json"

def contents_url(path_in_repo: str) -> str:
    """Returns the GitHub API URL for a specific file."""
    return f"https://api.github.com/repos/{GITHUB_OWNER}/{GITHUB_REPO}/contents/{path_in_repo}"

def validate():
    """Ensure critical config exists before pushing."""
    if not GITHUB_TOKEN:
        raise EnvironmentError("GitHub token is missing.")