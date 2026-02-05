# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

nlm4cl is a Claude Code skill that integrates with Google NotebookLM. It uses browser automation (Patchright/Playwright) to authenticate with Google and query NotebookLM notebooks.

## Commands

All commands are run through `scripts/run.py` which manages the virtual environment:

```bash
# Setup environment (auto-runs on first use)
python3 scripts/run.py setup_environment

# Authentication
python3 scripts/run.py auth_manager setup    # Interactive login
python3 scripts/run.py auth_manager status   # Check auth status
python3 scripts/run.py auth_manager validate # Test if auth works

# Notebook management
python3 scripts/run.py notebook_manager add --url URL --name NAME --description DESC --topics TOPICS
python3 scripts/run.py notebook_manager list
python3 scripts/run.py notebook_manager activate --id ID

# Query NotebookLM
python3 scripts/run.py ask_question --question "your question"
python3 scripts/run.py ask_question --question "your question" --notebook-id ID
```

## Architecture

### Script Runner (`scripts/run.py`)
Entry point that ensures the virtual environment exists and validates script names against a whitelist (`ALLOWED_SCRIPTS`) to prevent command injection.

### Browser Automation
- **`browser_utils.py`**: `BrowserFactory` launches persistent Chrome contexts with anti-detection features. `StealthUtils` provides human-like typing and clicking.
- **`browser_session.py`**: Session handling
- Uses Patchright (Playwright fork) with real Chrome (not Chromium)
- Cookies are manually injected due to Playwright bug #36139 where session cookies don't persist

### Authentication (`auth_manager.py`)
`AuthManager` handles Google login via browser, stores encrypted cookies in `data/browser_state/state.json.enc`, and enforces session expiration (default 7 days, configurable via `NOTEBOOKLM_SESSION_MAX_AGE_DAYS`).

### Notebook Library (`notebook_manager.py`)
`NotebookLibrary` maintains a JSON-based registry of notebooks with metadata (topics, tags, use counts). Stores in `data/library.json`.

### Security (`security_utils.py`)
- `URLValidator`: Validates NotebookLM URLs (SSRF prevention)
- `RateLimiter`: 10 requests/minute sliding window
- `SecureStorage`: XOR encryption with random salt for credential storage
- `SecurityLogger`: Audit logging to `data/security.log`

### Query Flow (`ask_question.py`)
1. Check authentication
2. Launch persistent browser context with cookie injection
3. Navigate to notebook URL
4. Wait for query input using CSS selectors from `config.py`
5. Type question with human-like delays
6. Poll for response stability (3 consecutive identical reads)
7. Return answer with follow-up reminder

## Configuration

Environment variables (with bounds checking in `config.py`):
- `NOTEBOOKLM_LOGIN_TIMEOUT_MINUTES`: 1-30 (default: 10)
- `NOTEBOOKLM_QUERY_TIMEOUT_SECONDS`: 10-300 (default: 120)
- `NOTEBOOKLM_SESSION_MAX_AGE_DAYS`: 1-30 (default: 7)
- `CONTAINER`: Set to 'true' to enable `--no-sandbox` for Docker

## Data Directory

`data/` (gitignored) contains:
- `browser_state/state.json.enc`: Encrypted cookies
- `browser_state/browser_profile/`: Chrome profile for fingerprint consistency
- `library.json`: Notebook registry
- `security.log`: Audit log
- `error.log`: Application errors
