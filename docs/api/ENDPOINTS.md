# API Development Guide

## Quick Reference

### Scenarios Endpoint

**Get All Scenarios**
```
GET /api/v1/scenarios
Response: List of Scenario objects
```

**Get Scenario Details**
```
GET /api/v1/scenarios/{scenario_id}
Response: ScenarioDetailResponse
```

### Labs Endpoint

**List User Labs**
```
GET /api/v1/labs
Response: List of Lab objects (filtered by current user)
```

**Get Lab Details**
```
GET /api/v1/labs/{lab_id}
Response: LabDetailResponse with resources and access state
```

**Launch Lab**
```
POST /api/v1/scenarios/{scenario_id}/launch
Body: LabLaunchRequest { team_id? }
Response: LabResponse with status=pending
Action: Returns immediately, job queued for provisioning
```

**Reset Lab**
```
POST /api/v1/labs/{lab_id}/reset
Response: LabResponse with status=resetting
Action: Returns immediately, job queued
```

**Destroy Lab**
```
POST /api/v1/labs/{lab_id}/destroy
Response: LabResponse with status=destroying
Action: Returns immediately, job queued
```

### Auth Endpoints

**Login**
```
GET /api/v1/auth/login
Response: Redirect to Authentik
```

**Callback**
```
GET /api/v1/auth/callback?code=...&state=...
Response: Sets session cookie, redirects to dashboard
```

**Get Current User**
```
GET /api/v1/me
Requires: Valid session cookie
Response: CurrentUserResponse
```

**Logout**
```
POST /api/v1/auth/logout
Response: Clears session cookie
```

## Common Response Formats

### Error Response
```json
{
  "detail": "Error message here"
}
```

HTTP Status Codes:
- 200: OK
- 201: Created
- 400: Bad Request
- 401: Unauthorized
- 403: Forbidden
- 404: Not Found
- 500: Internal Server Error
- 501: Not Implemented

## Testing the API

### Using curl

```bash
# Get scenarios
curl http://localhost:8000/api/v1/scenarios

# Launch lab
curl -X POST http://localhost:8000/api/v1/scenarios/1/launch \
  -H "Content-Type: application/json" \
  -d '{"scenario_id": 1}'

# Check status
curl http://localhost:8000/api/v1/labs/1
```

### Using Python requests

```python
import requests

# Get API base URL
BASE_URL = "http://localhost:8000"

# Get scenarios
response = requests.get(f"{BASE_URL}/api/v1/scenarios")
scenarios = response.json()
print(scenarios)

# Launch lab
response = requests.post(
    f"{BASE_URL}/api/v1/scenarios/1/launch",
    json={"scenario_id": 1}
)
lab = response.json()
print(lab)
```

## Implementing New Endpoints

### 1. Add Route Handler

```python
# In src/routes/new_feature.py
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from src.db.database import get_db_session

router = APIRouter(prefix="/api/v1/new", tags=["new-feature"])

@router.get("/items")
async def list_items(db: AsyncSession = Depends(get_db_session)):
    # Implementation
    return []
```

### 2. Include in Main App

```python
# In src/main.py
from src.routes import new_feature
app.include_router(new_feature.router)
```

### 3. Add Schema (if needed)

```python
# In src/schemas/schema.py
class ItemResponse(BaseModel):
    id: int
    name: str
    class Config:
        from_attributes = True
```

### 4. Add Tests

```python
# In tests/test_new_feature.py
def test_list_items(client):
    response = client.get("/api/v1/new/items")
    assert response.status_code == 200
    assert isinstance(response.json(), list)
```

## Role-Based Access Control (Future)

The system uses role-based access control. Skeleton for future implementation:

```python
# In src/middleware/auth.py (future)
async def require_role(roles: list[str]):
    async def _check_role(current_user = Depends(get_current_user)):
        if not any(role in current_user.roles for role in roles):
            raise HTTPException(status_code=403, detail="Forbidden")
        return current_user
    return _check_role

# Usage in handlers
@router.post("/admin/users")
async def create_user(
    user: UserCreate,
    current_user = Depends(require_role(["admin"])),
):
    # Implementation
```
