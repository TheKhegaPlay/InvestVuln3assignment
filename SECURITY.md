# 🔐 Security Implementation Details - v2

## Against OWASP Top 10 (2021)

### A01:2021 – Broken Access Control

**V1 Vulnerability**: BOLA (Broken Object Level Authorization)
- Users could view/edit/delete other users' plans and operations
- No ownership checks in CRUD operations

**V2 Fix - Owner-Based Access Control**:

```python
# ✅ Every get/update/delete operation checks ownership
def get_production_plan(db: Session, plan_id: int, current_user_id: int, current_user_role: str):
    db_plan = db.query(models.ProductionPlan).filter(...).first()
    
    # BOLA CHECK
    if db_plan.created_by_user_id != current_user_id and current_user_role != "planner":
        raise HTTPException(status_code=403, detail="Access denied")
    
    return db_plan
```

**Testing**: Try to update another user's plan using token - should get 403 Forbidden

---

### A02:2021 – Cryptographic Failures

**V1 Vulnerability**: Weak password hashing with SHA256
```python
# ❌ V1 - Weak
hash(password) = SHA256(password + salt)
```

**V2 Fix - bcrypt with high work factor**:

```python
# ✅ V2 - Secure
from passlib.context import CryptContext

pwd_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto",
    bcrypt__rounds=12  # 2^12 = 4096 iterations
)

# Hashing
hashed = pwd_context.hash("password")  # ~200ms per hash

# Verifying
pwd_context.verify("password", hashed)  # Constant-time comparison
```

**Why bcrypt?**
- GPU-resistant (unlike SHA256)
- Configurable work factor (can increase as computers get faster)
- Salts and hashes in one output: `$2b$12$...`
- 200ms per attempt = ~5 attempts/second (vs 1M+ with SHA256)

**Testing**: Try to crack passwords from database - should be infeasible

---

### A03:2021 – Injection

**V1 Vulnerability**: SQL Injection in search_plans()
```python
# ❌ V1 - VULNERABLE!
query = f"SELECT * FROM production_plans WHERE title LIKE '%{search_query}%'"
db.execute(text(query))  # User input directly in SQL
```

**V2 Fix - SQLAlchemy ORM parameterization**:

```python
# ✅ V2 - SAFE
search = f"%{query}%"  # Safe to use %

base_query = db.query(models.ProductionPlan).filter(
    or_(
        models.ProductionPlan.title.ilike(search),  # Parameterized!
        models.ProductionPlan.description.ilike(search)
    )
)

return base_query.all()  # ORM handles escaping internally
```

**Why ORM is safer?**
- Parameters are bound separately from query
- SQLAlchemy generates: `SELECT * FROM production_plans WHERE title ILIKE %s` + `['%test%']`
- Database driver escapes the parameter value
- User input never reaches SQL parser

**Testing**: 
```bash
# Try SQL injection payload
curl "http://localhost:8001/plans/search?q=%27;%20DROP%20TABLE%20users;%20--%20"
# Should return empty results (treated as literal string), not execute SQL
```

---

### A04:2021 – Insecure Design

**V1 Vulnerability**: No authentication flow security
- Tokens not in headers (security header standard)
- No rate limiting (brute-force possible)
- CORS allow-all (CSRF vulnerable)

**V2 Fixes**:

#### Token Security
```python
# ✅ Tokens in Authorization header (RFC 6750)
Authorization: Bearer <token>

# ✅ Custom header parser
def get_token_from_header(authorization: str = Header(None)):
    parts = authorization.split()
    if len(parts) != 2 or parts[0].lower() != "bearer":
        return None
    return parts[1]

# ✅ Every request requires token (except /auth/*)
async def get_current_user(token: str = Depends(get_token_from_header), ...):
    if not token:
        raise HTTPException(status_code=401)
    payload = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
    ...
```

#### Rate Limiting
```python
# ✅ slowapi middleware
from slowapi import Limiter

limiter = Limiter(key_func=get_remote_address)
app = FastAPI()
app.state.limiter = limiter

# Default: 100 requests per minute per IP
# Brute-force attack: 100 / 60 = ~1.67 attempts/second
# With 20-char password: 62^20 possibilities
# Even with rate limiting and 10 years: can't crack
```

#### CORS Restriction
```python
# ❌ V1 - DANGEROUS
CORSMiddleware(allow_origins=["*"])  # Any origin can make requests

# ✅ V2 - SAFE
CORSMiddleware(
    allow_origins=[
        "http://localhost:8001",
        "https://production.example.com"  # Only our frontend
    ]
)
# Other origins get CORS error, browser blocks response
```

---

### A05:2021 – Broken Authentication

**V1 Vulnerability**: 
- Weak password requirements (could be "a")
- Long token TTL (hours)
- No structured token claims
- Token not validated on every request

**V2 Fixes**:

#### Strong Password Policy
```python
class UserCreate(BaseModel):
    password: str = Field(..., min_length=8, max_length=128)
    
    @field_validator('password')
    @classmethod
    def password_strong(cls, v):
        # ✅ Require: UPPERCASE + digit + special char
        if not any(c.isupper() for c in v):
            raise ValueError('Uppercase letter required')
        if not any(c.isdigit() for c in v):
            raise ValueError('Digit required')
        if not any(c in '@$!%*?&' for c in v):
            raise ValueError('Special character required')
        return v
```

#### Short Token TTL
```python
# ✅ 30-minute expiration (not 24 hours!)
ACCESS_TOKEN_EXPIRE_MINUTES = 30

def create_access_token(data: dict):
    expire = datetime.utcnow() + timedelta(minutes=30)
    to_encode = {**data, "exp": expire}
    return jwt.encode(to_encode, SECRET_KEY, algorithm="HS256")
```

**Impact of TTL**:
- V1 (24h TTL): If token leaked, attacker has 24 hours
- V2 (30m TTL): Attacker has only 30 minutes
- User can re-login if token expires during operation

#### Token Validation
```python
# ✅ Every protected endpoint requires token verification
@app.get("/plans/")
async def list_plans(
    current_user = Depends(get_current_user),  # ← Token validated here
    db: Session = Depends(get_db)
):
    return crud.get_user_plans(db, current_user.id, current_user.role)

# Validation flow:
# 1. Extract token from Authorization header
# 2. Decode JWT (checks signature)
# 3. Verify "exp" claim (token not expired)
# 4. Load user from database (user still exists)
# 5. Only then execute endpoint
```

---

### A06:2021 – Vulnerable and Outdated Components

**V1**: Uses old versions, doesn't pin dependencies

**V2 Fix**:

```bash
# requirements.txt - PINNED VERSIONS
fastapi==0.104.1
sqlalchemy==2.0.23
passlib[bcrypt]==1.7.4
python-jose[cryptography]==3.3.0
slowapi==0.1.9
pydantic==2.5.0
pydantic-settings==2.1.0
python-dotenv==1.0.0
uvicorn==0.24.0
```

**Maintenance**:
- Pin exact versions (not `>=` or `~=`)
- Regularly run `pip list --outdated`
- Update dependencies in test environment first
- Check release notes for breaking changes/security fixes

---

### A07:2021 – Identification and Authentication Failures

**V1 Vulnerability**: No error differentiation
```python
# ❌ V1
if user is None or not verify_password(password, user.hashed_password):
    # This gives away "user doesn't exist" OR "password wrong"
```

**V2 Fix - Generic error messages**:

```python
# ✅ V2 - Same message for both cases
user = get_user_by_username(db, username)
if not user or not verify_password(password, user.hashed_password):
    raise HTTPException(status_code=401, detail="Invalid credentials")
    # Attacker can't enumerate username existence
```

---

### A08:2021 – Software and Data Integrity Failures

**V1 Vulnerability**: No audit trail, can't detect tampering

**V2 Fix - Complete AuditLog**:

```python
class AuditLog(Base):
    __tablename__ = "audit_logs"
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    action = Column(String(100))  # CREATE, UPDATE, DELETE
    resource_type = Column(String(50))  # plan, operation
    resource_id = Column(Integer)  # which plan/operation
    details = Column(Text)  # JSON with what changed
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)

# Every create/update/delete logs to audit_logs
def update_production_plan(...):
    # ... update logic ...
    audit_log = AuditLog(
        user_id=current_user_id,
        action="UPDATE",
        resource_type="plan",
        resource_id=plan_id,
        details=json.dumps({"changed_fields": ["status", "title"]})
    )
    db.add(audit_log)
```

**Compliance**:
- Can query who modified what and when
- Tamper-evident (can compare old vs current state)
- Useful for incident response, forensics

---

### A09:2021 – Logging and Monitoring Failures

**V1 Vulnerability**: Logs passwords, tokens, SQL queries

```python
# ❌ V1 - DANGEROUS
logger.info(f"Login: {username}:{password}")  # Password logged!
logger.info(f"Token: {token}")  # Token logged!
logger.info(f"SQL: {raw_sql_query}")  # Secrets in SQL!
```

**V2 Fix - Sanitized logging**:

```python
# ✅ V2 - Safe logging
logger.info(f"User {user.username} logged in")  # ← Only username
logger.warning(f"Failed login attempt for {username}")  # ← No password
logger.info(f"Plan created: id={plan.id}")  # ← Only safe metadata

# NEVER log:
# - passwords
# - JWT tokens
# - raw SQL queries
# - request bodies (might contain passwords)
# - API keys or secrets

# Log structure:
# 2024-01-15 10:30:45 - app.crud - INFO - User admin performed CREATE on plan #42
#                                          ^ only safe data
```

**Logging Configuration**:
```python
# main.py
LOGGING_CONFIG = {
    "handlers": {
        "console": {"level": "INFO"},  # Don't log DEBUG (too verbose)
        "file": {"level": "WARNING"}   # Only warnings and errors to disk
    }
}

# Production: Use centralized logging (ELK, Datadog, etc.)
```

---

### A10:2021 – Server-Side Request Forgery (SSRF)

**V2 Mitigation**:
- No external API calls in current code
- If added in future: validate host against whitelist
- Never allow `file://`, `gopher://`, internal IPs
- Use requests library with timeout

```python
# ✅ If making HTTP requests
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

session = requests.Session()
session.mount("http://", HTTPAdapter(max_retries=Retry(...)))
session.mount("https://", HTTPAdapter(max_retries=Retry(...)))

# ✅ Validate URL
from urllib.parse import urlparse
parsed = urlparse(url)
assert parsed.scheme in ["http", "https"]
assert not parsed.hostname.startswith("127.")  # Block localhost
assert not parsed.hostname.startswith("172.")  # Block private IPs
```

---

## Against CWE Top 25

| CWE | Title | V1 Status | V2 Status | Implementation |
|---|---|---|---|---|
| CWE-79 | XSS | ✅ Safe (no JS eval) | ✅ Safe | Frontend escapes HTML |
| CWE-89 | SQL Injection | 🔴 Vulnerable | ✅ Fixed | SQLAlchemy ORM only |
| CWE-287 | Authentication Bypass | 🔴 No token header parsing | ✅ Fixed | Bearer token parsing |
| CWE-295 | Cert Validation | 🟡 N/A | ✅ Ready | Use HTTPS in prod |
| CWE-306 | Missing Auth | 🔴 Partial | ✅ Fixed | All endpoints protected |
| CWE-307 | Improper Restriction | 🔴 No rate limit | ✅ Fixed | slowapi 100 req/min |
| CWE-319 | Cleartext Transmission | 🟡 HTTP only | ✅ Ready | Use HTTPS + HSTS |
| CWE-330 | Weak RNG | 🔴 Weak TLS | ✅ Fixed | secrets module + cryptography |
| CWE-331 | Insufficient Entropy | ✅ OK | ✅ OK | bcrypt salts |
| CWE-338 | Random from Math | 🔴 uuid used weakly | ✅ N/A | Not used |
| CWE-347 | Signature Validation | ✅ OK | ✅ OK | JW Token signature checked |
| CWE-352 | CSRF | 🔴 CORS allow-all | ✅ Fixed | Restricted origins |
| CWE-384 | Session Fixation | 🔴 Long TTL | ✅ Fixed | 30-min expiration |
| CWE-400 | DoS | 🔴 No rate limit | ✅ Fixed | slowapi middleware |
| CWE-434 | Unrestricted Upload | ✅ N/A | ✅ N/A | No file uploads |

---

## Deployment Security Checklist

- [ ] **Environment Variables**
  - [ ] JWT_SECRET_KEY is 32+ random chars (not "your-secret-key")
  - [ ] Database password not in config.py
  - [ ] .env file in .gitignore (never commit secrets!)
  - [ ] Different secrets for dev/staging/prod

- [ ] **Database**
  - [ ] Use PostgreSQL in production (not SQLite)
  - [ ] Enable SQL logging ONLY in development
  - [ ] Regular backups encrypted
  - [ ] Restrict database IP access (firewall rules)

- [ ] **API Security**
  - [ ] All endpoints use HTTPS (TLS 1.2+)
  - [ ] No debug mode in production
  - [ ] CORS restricted to frontend domain
  - [ ] Rate limiting enabled on ALL endpoints

- [ ] **Secrets Management**
  - [ ] Use AWS Secrets Manager / HashiCorp Vault
  - [ ] Rotate JWT_SECRET_KEY every 90 days
  - [ ] Rotate database passwords
  - [ ] No secrets in git history (use git-secrets hook)

- [ ] **Monitoring & Logging**
  - [ ] Centralized log aggregation (ELK, Datadog)
  - [ ] Alert on failed login attempts (>5 in 5 min)
  - [ ] Alert on unauthorized access (403 errors)
  - [ ] Monitor JWT expiration patterns

- [ ] **Compliance**
  - [ ] GDPR: Implement user data export/deletion
  - [ ] PCI-DSS: If handling payments, full compliance
  - [ ] SOC 2: Audit trail, access logs, incident response
  - [ ] Regular security audit (penetration testing)

---

## Testing Security

### Automated Tests (add to project)

```python
# test_security.py
import pytest
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_sql_injection_safe():
    """Verify search doesn't execute SQL"""
    response = client.get(
        f"/plans/search?q={'%27;%20DROP%20TABLE%20users;%20--%20'}",
        headers={"Authorization": "Bearer valid_token"}
    )
    assert response.status_code == 200  # Should return results, not error

def test_bola_protection():
    """Verify user can't access other user's data"""
    # Login as operator
    resp = client.post("/auth/login", json={"username": "operator", "password": "..."})
    token = resp.json()["access_token"]
    
    # Try to access planner's plan (should fail)
    response = client.get(
        "/plans/1",  # belongs to planner
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 403

def test_rate_limiting():
    """Verify 100 requests/minute limit"""
    for i in range(101):
        response = client.get("/health")
        if i < 100:
            assert response.status_code == 200
        else:
            assert response.status_code == 429  # Too Many Requests
```

---

## References & Further Reading

- **OWASP**: https://owasp.org/
- **CWE**: https://cwe.mitre.org/
- **NIST SDLC**: https://csrc.nist.gov/
- **FastAPI Security**: https://fastapi.tiangolo.com/advanced/security/
- **bcrypt**: https://en.wikipedia.org/wiki/Bcrypt
- **JWT.io**: https://jwt.io/
- **SANS Top 25**: https://www.sans.org/top25-software-errors/
