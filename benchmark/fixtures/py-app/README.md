# shop (Python)

Small FastAPI + SQLite order service fixture.

## Setup

```bash
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
```

## Run tests

```bash
.venv/bin/pytest
```

## Run locally

```bash
.venv/bin/uvicorn app.main:app --reload
```
