# 🔒 Production Planning System - Secure V2

## Overview

**V2** is the **fully secured** version of the Production Planning System, implementing all OWASP and CWE best practices to eliminate the 10 intentional vulnerabilities from V1.

## 🎯 Security Improvements from V1

| Vulnerability | V1 Issue | V2 Fix |
|---|---|---|
| **#1 SQL Injection** | String concatenation in search_plans() | ✅ SQLAlchemy ORM parameterized queries |
| **#2 Weak Hashing** | SHA256 (salted but weak) | ✅ bcrypt with 12 rounds (passlib) |
| **#3 BOLA** | No owner checks on read/update/delete | ✅ `created_by_user_id` checks in all CRUD operations |
| **#4 Hardcoded Secrets** | JWT_SECRET_KEY in config.py | ✅ .env file with BaseSettings (pydantic) |
| **#5 Insecure Logging** | Logs passwords, tokens, SQL queries | ✅ No sensitive data logged, structured logging (username + action only) |
| **#6 Weak Input Validation** | Minimal Pydantic checks | ✅ `Field(min_length, max_length, ge, le, regex)` strict validation |
| **#7 Sensitive Data Exposure** | Password hash in API response | ✅ Separate response models without hashed_password |
| **#8 Resource Exhaustion** | No rate limiting, CORS allow-all | ✅ slowapi (100 req/min), restricted CORS origins |
| **#9 Short Token TTL** | 24+ hour token expiration | ✅ 30-minute token TTL to minimize leaked token impact |
| **#10 No Audit Trail** | AuditLog table created but unused | ✅ Full AuditLog implementation: CREATE/UPDATE/DELETE logged with user_id, action, resource_type, resource_id, timestamp |

## 🚀 Quick Start

### Installation

```bash
# Clone and setup
cd production-mvp-v2

# Create virtual environment
python -m venv venv
source venv/Scripts/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env and set a strong JWT_SECRET_KEY (at least 32 chars)
```

### Running the Server

```bash
python -m uvicorn main:app --host 0.0.0.0 --port 8001 --reload
```

Server will run on: **http://localhost:8001**

Open browser to http://localhost:8001/frontend/ (or serve the static files)

### Test Credentials

The database is auto-initialized with test users (bcrypt hashed passwords):

| Username | Password | Role |
|---|---|---|
| admin | AdminPass123! | planner |
| master | MasterPass123! | master |
| operator | OperatorPass123! | operator |

## 🏗️ Architecture

### Backend (FastAPI + SQLAlchemy)

```
main.py              # FastAPI app with middleware, rate limiting, error handling
config.py            # Settings from .env (BaseSettings pattern)
database.py          # SQLAlchemy setup, bcrypt context, init_db()
models.py            # SQLAlchemy ORM models with relationships
schemas.py           # Pydantic schemas with Field validation
crud.py              # CRUD functions with BOLA checks + AuditLog
routers/
  ├── auth.py        # JWT login/register with proper error messages
  ├── plans.py       # Plan CRUD with BOLA protection
  └── operations.py  # Operation CRUD with role-based access
```

### Frontend (SPA - HTML/CSS/JS)

```
frontend/
  ├── index.html    # Responsive Bootstrap 5 UI
  ├── script.js     # API client with token management
  └── style.css     # Modern gradient design
```

### Database Schema

```sql
users (id, username, email, hashed_password[bcrypt], role, created_at)
production_plans (id, title, description, status, planned_quantity, created_by_user_id, created_at, updated_at)
production_operations (id, plan_id, operation_name, status, planned_hours, performed_by_user_id, performed_at, created_at)
audit_logs (id, user_id, action, resource_type, resource_id, details, timestamp)
```

## 🔐 Security Features

### Authentication & Authorization

✅ **JWT Tokens**
- 30-minute expiration (short TTL)
- Signed with HS256 algorithm
- Extracted from `Authorization: Bearer <token>` header
- No logging of tokens in any operation

✅ **BOLA (Broken Object Level Authorization) Protection**
- Check `created_by_user_id` or user role for all GET/PUT/DELETE operations
- Users can only access their own resources (except planners/masters)
- Example: `if plan.created_by_user_id != current_user.id and current_user.role != "planner": raise HTTPException(403)`

✅ **Role-Based Access Control (RBAC)**
- **planner**: Create plans, view all plans, all role management
- **master**: Create operations, view all plans, modify plans
- **operator**: Complete operations, view own operations
- Enforced both on frontend (UX) and backend (security)

### Password Security

✅ **bcrypt Hashing**
- Work factor: 12 rounds (CPU-hard, GPU-resistant)
- Salts automatically generated
- Uses passlib library with built-in deprecated scheme handling
- Never store plain passwords

### Input Validation

✅ **Pydantic Field Constraints**
```python
username: str = Field(..., min_length=3, max_length=50)
email: EmailStr
password: str = Field(..., min_length=8)
planned_quantity: int = Field(..., ge=1, le=1000000)
```

✅ **Password Strength Requirements**
- Minimum 8 characters
- Must contain uppercase letter
- Must contain digit
- Must contain special character (@$!%*?&)

### Secrets Management

✅ **.env File Pattern**
- All secrets in `.env` file (git-ignored)
- No hardcoded values in source code
- BaseSettings auto-loads from environment
- Example variables:
  - JWT_SECRET_KEY (32+ char minimum)
  - JWT_ALGORITHM (HS256)
  - ACCESS_TOKEN_EXPIRE_MINUTES (30)
  - DATABASE_URL
  - CORS_ORIGINS
  - RATE_LIMIT_PER_MINUTE

### Logging & Audit Trail

✅ **No Sensitive Data in Logs**
- Passwords: NEVER logged
- Tokens: NEVER logged
- SQL queries: NEVER logged (echo=False)
- Only logged: `User {username} performed {action}`

✅ **Full AuditLog Implementation**
- Every CREATE/UPDATE/DELETE recorded
- Fields: user_id, action, resource_type, resource_id, details (JSON), timestamp
- Indexed by timestamp for fast retrieval
- Can be queried for compliance reports

### API Response Security

✅ **Separate Response Models**
```python
class UserResponse(BaseModel):
    id: int
    username: str
    email: str
    role: str
    created_at: datetime
    # ✅ hashed_password NOT included!!!
```

✅ **Parameterized Queries**
- No raw SQL strings
- SQLAlchemy ORM handles escaping
- `.filter()`, `.filter_by()` are safe by default

### Rate Limiting

✅ **slowapi Middleware**
- Default: 100 requests per 60 seconds
- Per-IP basis
- Returns 429 Too Many Requests
- Prevents brute-force password attacks, DDoS

### CORS Configuration

✅ **Restricted Origins**
```python
CORS_ORIGINS = [
    "http://localhost:8001",
    "http://127.0.0.1:8001",
    # Add production domain here
]
```
✅ NOT using `allow_origins=["*"]` (🔴 vulnerability in V1)

## 📊 API Endpoints

### Authentication
- `POST /auth/register` - Register new user
- `POST /auth/login` - Login, get JWT token
- `GET /auth/me` - Get current user info

### Production Plans
- `GET /plans/` - List all accessible plans
- `POST /plans/` - Create new plan (planner/master only)
- `GET /plans/{id}` - Get single plan (with BOLA)
- `PUT /plans/{id}` - Update plan (creator/planner only)
- `DELETE /plans/{id}` - Delete plan (creator/planner only)
- `GET /plans/search?q=...` - Search plans (parameterized)
- `GET /plans/{id}/operations` - Get plan's operations

### Production Operations
- `POST /operations/{plan_id}` - Create operation (master only)
- `GET /operations/{id}` - Get operation (with BOLA)
- `PUT /operations/{id}/status` - Update status (operator can complete own)

## 🧪 Testing Security

### Test BOLA Protection
```javascript
// Login as operator, get token
// Try to create operation (should fail - only master can)
// Try to complete other user's operation (should fail)
```

### Test Input Validation
```javascript
// Send password without special char (should fail)
// Send plan quantity > 1000000 (should fail)
// Search with SQL injection payload: "'; DROP TABLE users; --" (safe, still searches as text)
```

### Test Rate Limiting
```bash
# Make 101+ requests in 60 seconds (after 100, should get 429)
for i in {1..110}; do curl http://localhost:8001/health; done
```

### Verify Logging
- No passwords in `app.log`
- No tokens in `app.log`
- Only see: "User admin logged in" style entries

## 📝 Comparison with V1

See [../production-mvp-v1/README.md](../production-mvp-v1/README.md) for details on V1's intentional vulnerabilities.

### Side-by-Side Security

| Feature | V1 | V2 |
|---|---|---|
| Password hashing | SHA256 | bcrypt (12 rounds) |
| Token TTL | Many hours | 30 minutes |
| BOLA protection | ❌ None | ✅ creator_id checks |
| Rate limiting | ❌ None | ✅ 100 req/min |
| Secrets management | Hardcoded | .env file |
| Input validation | Minimal | Pydantic Field constraints |
| SQL safety | String concat (injection!) | ORM only |
| Logging | Contains passwords | Sanitized, no secrets |
| CORS | allow_all | Specific origins |
| AuditLog | Table created, unused | Full implementation |

## 🛡️ Production Deployment Checklist

- [ ] Change JWT_SECRET_KEY to 32+ random characters
- [ ] Set DATABASE_URL to production database
- [ ] Restrict CORS_ORIGINS to your domain only
- [ ] Set DEBUG=False in production
- [ ] Use HTTPS/TLS for all communication
- [ ] Rotate JWT_SECRET_KEY periodically
- [ ] Monitor audit logs for suspicious activity
- [ ] Set up log rotation (app.log can grow large)
- [ ] Use environment secrets manager (AWS Secrets, HashiCorp Vault)
- [ ] Enable HSTS header for HTTPS enforcement
- [ ] Set up WAF (Web Application Firewall)
- [ ] Regular security audits and penetration testing

## 📚 Technologies

- **Framework**: FastAPI 0.104.0+
- **ORM**: SQLAlchemy 2.0+
- **Password Hashing**: passlib[bcrypt] 1.7.4+
- **JWT**: python-jose[cryptography] 3.3.0+
- **Rate Limiting**: slowapi 0.1.9+
- **Secrets**: python-dotenv 1.0.0+
- **Validation**: Pydantic 2.0+ with pydantic-settings
- **Database**: SQLite (development), can scale to PostgreSQL
- **Frontend**: HTML5 + Bootstrap 5.3 + Vanilla JS

## 🔗 References

- OWASP Top 10: https://owasp.org/www-project-top-ten/
- CWE Top 25: https://cwe.mitre.org/top25/
- NIST Secure SDLC: https://csrc.nist.gov/
- FastAPI Security: https://fastapi.tiangolo.com/advanced/security/
- Pydantic: https://docs.pydantic.dev/

## 📄 License

Educational material for security training.
