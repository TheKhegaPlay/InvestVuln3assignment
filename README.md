# AI-Assisted Production Planning System - README

## 🤖 Overview

This is an AI-assisted version of the Production Planning System MVP, generated using advanced AI models (Claude 3.5 Sonnet) with active guidance from GitHub Copilot.

### Key Differences from Assignment 1

| Aspect | Assignment 1 | Assignment 2 |
|--------|--------------|--------------|
| Development Approach | Manual | AI-Assisted |
| Port | 8001 | 8002 |
| Database | production_v2.db | production_ai.db |
| Log File | app.log | app_ai.log |

## 🚀 Quick Start

```bash
# Setup
python -m venv venv
source venv/Scripts/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt

# Configuration
cp .env.example .env
# Edit .env and set JWT_SECRET_KEY if needed

# Run
python -m uvicorn main:app --host 0.0.0.0 --port 8002 --reload

# Access
# API: http://localhost:8002
# Docs: http://localhost:8002/api/docs
# Frontend: http://localhost:8002/frontend/
```

## 🔐 Security Features

- ✅ bcrypt password hashing (12 rounds)
- ✅ JWT authentication (30-minute expiration)
- ✅ BOLA protection on all resources
- ✅ Full AuditLog implementation
- ✅ Rate limiting (100 req/min)
- ✅ Parameterized queries (no SQL injection)
- ✅ Strict input validation (Pydantic)
- ✅ No sensitive data logging
- ✅ Explicit CORS origins
- ✅ Security-focused error handling

## 📊 AI Tools Used

- **Primary:** Claude 3.5 Sonnet (code generation, architecture design)
- **Secondary:** GitHub Copilot (code completion, suggestions)
- **Validation:** Manual security review

## 📁 Project Structure

```
production-planning-mvp-ai/
├── main.py              # FastAPI app with middleware
├── config.py            # Settings from .env
├── database.py          # SQLAlchemy setup, bcrypt
├── models.py            # ORM models with relationships
├── schemas.py           # Pydantic validation schemas
├── crud.py              # Business logic with BOLA
├── routers/
│   ├── auth.py         # JWT authentication
│   ├── plans.py        # Production plan CRUD
│   └── operations.py   # Production operation CRUD
├── frontend/
│   ├── index.html      # Web UI
│   ├── style.css       # Styling
│   └── script.js       # JavaScript logic
├── requirements.txt    # Dependencies
└── .env.example        # Environment template
```

## 🧪 Test Credentials

```
Username: admin       | Password: AdminPass123!    | Role: planner
Username: master      | Password: MasterPass123!   | Role: master
Username: operator    | Password: OperatorPass123! | Role: operator
```

For more detailed security analysis, see `P6_Assignment_2_AI_MVP_Report.md`
