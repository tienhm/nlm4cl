"""
Configuration for NotebookLM Skill
Centralizes constants, selectors, and paths
"""

from pathlib import Path

# Paths
SKILL_DIR = Path(__file__).parent.parent
DATA_DIR = SKILL_DIR / "data"
BROWSER_STATE_DIR = DATA_DIR / "browser_state"
BROWSER_PROFILE_DIR = BROWSER_STATE_DIR / "browser_profile"
STATE_FILE = BROWSER_STATE_DIR / "state.json"
AUTH_INFO_FILE = DATA_DIR / "auth_info.json"
LIBRARY_FILE = DATA_DIR / "library.json"

# NotebookLM Selectors
QUERY_INPUT_SELECTORS = [
    "textarea.query-box-input",  # Primary
    'textarea[aria-label="Feld für Anfragen"]',  # Fallback German
    'textarea[aria-label="Input for queries"]',  # Fallback English
]

RESPONSE_SELECTORS = [
    ".to-user-container .message-text-content",  # Primary
    "[data-message-author='bot']",
    "[data-message-author='assistant']",
]

# Browser Configuration
import os

_BASE_BROWSER_ARGS = [
    '--disable-blink-features=AutomationControlled',  # Patches navigator.webdriver
    '--disable-dev-shm-usage',
    '--no-first-run',
    '--no-default-browser-check'
]

# Only add --no-sandbox in containerized environments where it's required
# WARNING: --no-sandbox disables Chrome's security sandbox - avoid if possible
if os.getenv('CONTAINER') == 'true' or os.getenv('DOCKER_CONTAINER') == 'true':
    BROWSER_ARGS = _BASE_BROWSER_ARGS + ['--no-sandbox']
else:
    BROWSER_ARGS = _BASE_BROWSER_ARGS

USER_AGENT = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'

# Timeouts - configurable via environment variables with security bounds
def _get_timeout(env_var: str, default: int, min_val: int, max_val: int) -> int:
    """
    Get timeout from environment with bounds checking.
    Prevents misconfiguration attacks via extreme timeout values.

    Args:
        env_var: Environment variable name
        default: Default value if not set
        min_val: Minimum allowed value
        max_val: Maximum allowed value

    Returns:
        Validated timeout value
    """
    try:
        value = int(os.getenv(env_var, default))
        if value < min_val or value > max_val:
            print(f"⚠️ {env_var}={value} out of range [{min_val}, {max_val}], using {default}")
            return default
        return value
    except (ValueError, TypeError):
        return default


# Configurable timeouts with security bounds
# LOGIN_TIMEOUT_MINUTES: 1-30 minutes (default: 10)
LOGIN_TIMEOUT_MINUTES = _get_timeout('NOTEBOOKLM_LOGIN_TIMEOUT_MINUTES', 10, 1, 30)

# QUERY_TIMEOUT_SECONDS: 10-300 seconds (default: 120)
QUERY_TIMEOUT_SECONDS = _get_timeout('NOTEBOOKLM_QUERY_TIMEOUT_SECONDS', 120, 10, 300)

# PAGE_LOAD_TIMEOUT: 5000-60000 ms (default: 30000)
PAGE_LOAD_TIMEOUT = _get_timeout('NOTEBOOKLM_PAGE_LOAD_TIMEOUT', 30000, 5000, 60000)

# SESSION_MAX_AGE_DAYS: 1-30 days (default: 7)
SESSION_MAX_AGE_DAYS = _get_timeout('NOTEBOOKLM_SESSION_MAX_AGE_DAYS', 7, 1, 30)
