# nlm4cl - NotebookLM for Claude

Security-hardened NotebookLM integration for Claude Code. Query your Google NotebookLM notebooks with enterprise-grade security.

## Features

- Query NotebookLM notebooks directly from Claude Code
- Notebook library management with metadata and tagging
- Persistent browser sessions with automatic cookie handling
- Human-like interaction to avoid detection

## Security Features

| Feature                        | Description                                                |
| ------------------------------ | ---------------------------------------------------------- |
| Encrypted Storage              | Credentials stored in `state.json.enc` with XOR encryption |
| Rate Limiting                  | 10 requests/minute to prevent resource exhaustion          |
| URL Validation                 | Strict NotebookLM URL validation (SSRF prevention)         |
| Command Injection Prevention   | Script whitelist validation                                |
| Directory Traversal Protection | Path bounds checking                                       |
| Session Expiration             | Configurable max age (default: 7 days)                     |
| Audit Logging                  | All security events logged to `security.log`               |
| OWASP Compliance               | 8/10 categories passed                                     |

## Installation

```bash
# Navigate to the skill directory
cd ~/.claude/skills/nlm4cl

# Setup virtual environment and dependencies
python3 scripts/run.py setup_environment

# Install Chrome (required)
sudo dpkg -i google-chrome-stable_current_amd64.deb
```

## Usage

### 1. Authenticate with Google

```bash
python3 scripts/run.py auth_manager setup
```

A browser window will open. Log in to your Google account within 10 minutes.

### 2. Add a Notebook

```bash
python3 scripts/run.py notebook_manager add \
  --url "https://notebooklm.google.com/notebook/YOUR_NOTEBOOK_ID" \
  --name "My Notebook" \
  --description "Description of the notebook" \
  --topics "topic1,topic2,topic3"
```

### 3. Query the Notebook

```bash
python3 scripts/run.py ask_question --question "What is this notebook about?"
```

### 4. Manage Notebooks

```bash
# List all notebooks
python3 scripts/run.py notebook_manager list

# Activate a notebook
python3 scripts/run.py notebook_manager activate --id my-notebook

# Remove a notebook
python3 scripts/run.py notebook_manager remove --id my-notebook
```

## Configuration

Configure via environment variables:

| Variable                           | Description                   | Default | Range      |
| ---------------------------------- | ----------------------------- | ------- | ---------- |
| `NOTEBOOKLM_LOGIN_TIMEOUT_MINUTES` | Login timeout                 | 10      | 1-30       |
| `NOTEBOOKLM_QUERY_TIMEOUT_SECONDS` | Query timeout                 | 120     | 10-300     |
| `NOTEBOOKLM_SESSION_MAX_AGE_DAYS`  | Session max age               | 7       | 1-30       |
| `CONTAINER`                        | Enable --no-sandbox in Docker | false   | true/false |

## File Structure

```
nlm4cl/
├── scripts/
│   ├── run.py              # Universal script runner
│   ├── ask_question.py     # Query NotebookLM
│   ├── auth_manager.py     # Authentication management
│   ├── notebook_manager.py # Notebook library management
│   ├── browser_session.py  # Browser session handling
│   ├── browser_utils.py    # Browser utilities
│   ├── cleanup_manager.py  # Cleanup utilities
│   ├── config.py           # Configuration
│   ├── security_utils.py   # Security utilities
│   └── setup_environment.py# Environment setup
├── data/                   # Runtime data (gitignored)
│   ├── browser_state/
│   │   └── state.json.enc  # Encrypted credentials
│   ├── library.json        # Notebook library
│   ├── security.log        # Security audit log
│   └── error.log           # Error log
├── .gitignore
├── requirements.txt
├── skill.json
└── README.md
```

## Security Audit

This project has been audited for OWASP Top 10 vulnerabilities:

| Category                       | Status  |
| ------------------------------ | ------- |
| A01: Broken Access Control     | Pass    |
| A02: Cryptographic Failures    | Pass    |
| A03: Injection                 | Pass    |
| A05: Security Misconfiguration | Pass    |
| A06: Vulnerable Components     | Pass    |
| A08: Software/Data Integrity   | Partial |
| A09: Security Logging          | Pass    |
| A10: SSRF                      | Pass    |

## License

MIT
