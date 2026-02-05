---
name: nlm4cl
description: Query Google NotebookLM notebooks. Use this skill when the user wants to search their NotebookLM knowledge base, ask questions about content in their notebooks, or retrieve information from NotebookLM.
user-invocable: true
---

# NotebookLM Integration Skill

Query your Google NotebookLM notebooks directly from Claude Code.

## Usage

### Query the active notebook
```bash
python3 ~/.claude/skills/nlm4cl/scripts/run.py ask_question --question "your question here"
```

### Query a specific notebook
```bash
python3 ~/.claude/skills/nlm4cl/scripts/run.py ask_question --question "your question" --notebook-id <id>
```

### List available notebooks
```bash
python3 ~/.claude/skills/nlm4cl/scripts/run.py notebook_manager list
```

### Add a new notebook
```bash
python3 ~/.claude/skills/nlm4cl/scripts/run.py notebook_manager add \
  --url "https://notebooklm.google.com/notebook/<id>" \
  --name "Name" \
  --description "Description" \
  --topics "topic1,topic2"
```

### Authentication
```bash
# Setup (opens browser for Google login)
python3 ~/.claude/skills/nlm4cl/scripts/run.py auth_manager setup

# Check status
python3 ~/.claude/skills/nlm4cl/scripts/run.py auth_manager status
```

## Prerequisites

- Google Chrome installed
- Authenticated with Google (run auth_manager setup)
- At least one notebook added to the library
