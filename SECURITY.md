## Security Guidelines for Cyber Range Portal

This document outlines security best practices and hardening steps already implemented and recommended for additional security.

### Current Security Controls

#### 1. Authentication & Authorization ✅

**Implemented:**
- OIDC integration with Authentik (external authorization server)
- Session-based authentication with secure HTTP-only cookies
- Role-based access control (RBAC) with three core roles:
  - `admin` - Full system access
  - `instructor` - Lab management and team oversight
  - `student` - Lab participation and submissions
- Automatic role mapping from Authentik groups
- User last-login tracking for audit purposes

**Code Sample:**
```python
async def get_current_user(
    request: Request,
    db: AsyncSession = Depends(get_db_session),
) -> User:
    """Get current authenticated user from session."""
    user_id = request.session.get("user_id")
    if not user_id:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return await db.execute(select(User).where(User.id == user_id))
```

#### 2. API Security ✅

**Implemented:**
- Pydantic models for request validation (prevents injection)
- Type hints throughout codebase (mypy compatible)
- Dependency injection for access control:
  ```python
  @router.get("/admin/users", response_model=list[UserResponse])
  async def list_users(
      db: AsyncSession = Depends(get_db_session),
      current_user = Depends(get_current_user),
      _ = Depends(require_role("admin")),
  ) -> list[UserResponse]:
  ```
- Input validation with Pydantic:
  ```python
  class FlagSubmissionRequest(BaseModel):
      flag_value: str = Field(..., min_length=1, max_length=500)
  ```

#### 3. Database Security ✅

**Implemented:**
- SQLAlchemy ORM prevents SQL injection
- Parameterized queries throughout
- No raw SQL execution
- Database connection pooling with limits:
  - pool_size: 20
  - max_overflow: 40
- Async database operations throughout

**Secure Query Pattern:**
```python
# ✅ Safe - uses parameterized queries
result = await db.execute(
    select(User).where(User.id == user_id)
)

# ❌ Avoid - raw SQL
result = await db.execute(f"SELECT * FROM users WHERE id = {user_id}")
```

#### 4. Secrets Management ✅

**Implemented:**
- All secrets in environment variables (never hardcoded)
- `.env.example` template for reference
- Pydantic settings validation
- OIDC credentials (client_id, client_secret) external
- NetBird API tokens external

**Configuration:**
```python
class Settings(BaseSettings):
    oidc_client_secret: str = ""  # Set via environment variable
    netbird_token: str = ""        # Set via environment variable
    session_secret: str = "change-me-to-random-secret-min-32-chars"
```

#### 5. Audit Logging ✅

**Implemented:**
- All sensitive operations logged
- Audit trail includes:
  - User (actor_user_id)
  - Action (event_type)
  - Resource (target_type, target_id)
  - Metadata (structured JSON)
  - Timestamp

**Logged Events:**
- User login/logout
- Lab launch/reset/destroy
- Flag submissions ✅/❌
- Hint injections
- Admin actions
- NetBird syncs

**Code Sample:**
```python
await audit_service.log_event(
    actor_user_id=current_user.id,
    event_type="flag_submitted",
    target_type="lab",
    target_id=lab_id,
    metadata={
        "flag_key": flag_key,
        "is_correct": is_correct,
        "points": flag_points,
    },
)
```

#### 6. Docker Security ✅

**Implemented:**
- Services run as non-root (specified in Dockerfiles)
- Secrets not embedded in images
- Volumes mounted read-only where appropriate
- Health checks on all services
- Network isolation (named network)

### Recommended Additional Controls

#### 1. Rate Limiting (MEDIUM Priority)

**Implementation:**
```bash
pip install slowapi
```

**Code:**
```python
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter

@app.post("/api/v1/auth/login")
@limiter.limit("5/minute")
async def login(request: Request):
    ...

@app.post("/api/v1/labs/{lab_id}/flags/submit")
@limiter.limit("10/minute")
async def submit_flag(lab_id: int, request: Request):
    ...
```

#### 2. CSRF Protection (MEDIUM Priority)

For state-changing operations (POST, PUT, DELETE):

```bash
pip install starlette-csrf
```

**Code:**
```python
from starlette_csrf import CsrfMiddleware

app.add_middleware(
    CsrfMiddleware,
    csrf_trusted_origins=["http://localhost:3000"],
    cookies_same_site="strict",
)
```

#### 3. Request Signing (HIGH Priority for Lab Operations)

For critical operations like lab destruction:

```python
import hmac
import hashlib

def sign_request(operation: str, lab_id: int, secret: str) -> str:
    """Create HMAC signature for request verification."""
    message = f"{operation}:{lab_id}".encode()
    signature = hmac.new(secret.encode(), message, hashlib.sha256).hexdigest()
    return signature

# In DELETE /api/v1/labs/{lab_id}/destroy:
expected_sig = sign_request("destroy", lab_id, settings.request_signing_secret)
if request.headers.get("X-Request-Signature") != expected_sig:
    raise HTTPException(status_code=403, detail="Invalid request signature")
```

#### 4. Field Encryption (MEDIUM Priority)

For sensitive data like flag values:

```bash
pip install sqlalchemy-utils
```

**Code:**
```python
from sqlalchemy_utils import EncryptedType

class Flag(Base):
    __tablename__ = "flags"
    
    id = Column(Integer, primary_key=True)
    value_hash = Column(String(256))
    # Encrypt actual flag if needed (for recovery/auditing)
    encrypted_value = Column(EncryptedType(String, settings.encryption_key))
```

#### 5. Row-Level Security (HIGH Priority)

For multi-tenant scenarios:

```python
# Example: Ensure students can only see their own labs
@router.get("/labs/{lab_id}")
async def get_lab(
    lab_id: int,
    current_user = Depends(get_current_user),
):
    lab = await db.get(Lab, lab_id)
    
    # Row-level access check
    if lab.owner_user_id != current_user.id:
        if not await auth_service.has_role(current_user.id, "admin"):
            raise HTTPException(status_code=403, detail="Access denied")
    
    return lab
```

#### 6. Content Security Policy (LOW Priority)

```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_methods=["GET", "POST", ...],
    allow_headers=["Content-Type", "Authorization"],
)

# Add CSP headers
@app.middleware("http")
async def add_security_headers(request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    return response
```

### Production Checklist

Before deploying to production:

- [ ] Change all default secrets (session_secret, passwords)
- [ ] Configure external Authentik instance with proper TLS
- [ ] Configure NetBird API access with service credentials
- [ ] Enable HTTPS/TLS for all endpoints
- [ ] Set up firewall rules to restrict access
- [ ] Configure database backups and retention
- [ ] Enable audit logging to persistent storage
- [ ] Set up log aggregation and monitoring
- [ ] Review and configure rate limiting
- [ ] Perform security audit and penetration testing
- [ ] Document incident response procedures
- [ ] Set up health checks and alerting

### Common Vulnerabilities & Mitigations

| Vulnerability | Status | Mitigation |
|---|---|---|
| SQL Injection | ✅ Safe | SQLAlchemy ORM, parameterized queries |
| XSS (Backend) | ✅ Safe | Input validation, Pydantic models |
| CSRF | ⚠️ TODO | Add CsrfMiddleware from starlette-csrf |
| Brute Force | ⚠️ TODO | Add rate limiting (slowapi) |
| Unauthorized Access | ✅ Safe | RBAC with dependency injection |
| Privilege Escalation | ✅ Safe | Role mapping from external IdP |
| Data Leakage | ⚠️ TODO | Add field encryption for sensitive data |
| DDoS | ⚠️ TODO | Add CDN/WAF in front of API |

### Compliance Considerations

If compliance requirements exist (HIPAA, PCI-DSS, SOC2):

1. **Data Classification**
   - Flag values = Sensitive
   - Audit logs = Sensitive
   - User credentials = Sensitive
   - Lab instructions = Public/Internal

2. **Retention Policies**
   - Audit logs: 90 days (configurable)
   - Lab data: Per scenario definition (TTL)
   - User sessions: 7 days

3. **Access Control**
   - Principle of least privilege (role-based)
   - Admin access to sensitive data logged
   - Data export audit trail

4. **Encryption**
   - TLS 1.3+ for all connections
   - Database encryption at rest (recommended)
   - Secrets encryption in environment

### Security Testing

#### Manual Testing Checklist

1. **Authentication**
   - [ ] Login with valid credentials works
   - [ ] Login with invalid credentials fails
   - [ ] Session expires after configured timeout
   - [ ] OIDC redirect_uri validation

2. **Authorization**
   - [ ] Student can't access admin endpoints
   - [ ] Instructor can't delete scenarios
   - [ ] Admin can access all endpoints

3. **Input Validation**
   - [ ] Empty flag values rejected
   - [ ] SQL injection attempts in search queries
   - [ ] XSS payload in scenario titles

4. **Audit Logging**
   - [ ] All admin actions logged
   - [ ] Lab lifecycle events recorded
   - [ ] Audit logs tamper-evident

#### Automated Testing

Future phases should include:
- OWASP ZAP security scanning
- Bandit for Python security checks
- SonarQube for code quality
- Dependency vulnerability scanning

### References

- https://owasp.org/Top10/
- https://cheatsheetseries.owasp.org/
- https://fastapi.tiangolo.com/advanced/security/
- https://www.postgresql.org/docs/security/

