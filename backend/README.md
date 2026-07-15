# Backend — Cross-Border Litigation Radar

## Setup
```bash
cd backend
python -m venv .venv
.venv\Scripts\activate           # Windows PowerShell
# source .venv/bin/activate      # macOS/Linux
pip install -r requirements.txt
copy .env.example .env
```

## Run
```bash
uvicorn app.main:app --reload --port 8000
# open http://localhost:8000/docs
# health:  http://localhost:8000/health
```

## Test
```bash
pytest
```
