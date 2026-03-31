# Development Quick Reference

## 🚀 Most Common Tasks

### Start Development
```bash
docker compose up -d
docker compose logs -f api
```

### Run Tests
```bash
docker compose exec api pytest
docker compose exec api pytest -v tests/test_health.py
docker compose exec api pytest --cov=src
```

### Code Formatting
```bash
docker compose exec api black src/
docker compose exec api isort src/
docker compose exec api flake8 src/
docker compose exec api mypy src/
```

### Database Operations
```bash
# Execute migrations
docker compose exec api alembic upgrade head

# Create new migration
docker compose exec api alembic revision --autogenerate -m "Add status field"

# View current state
docker compose exec api alembic current

# Downgrade one
docker compose exec api alembic downgrade -1

# Direct database access
docker compose exec postgres psql -U cyber_range cyber_range
```

### Check Logs
```bash
# All services
docker compose logs -f

# Specific service
docker compose logs -f api
docker compose logs -f worker

# Last 100 lines, follow
docker compose logs -f -n 100 api
```

### Access Containers
```bash
# API shell
docker compose exec api bash

# Database shell
docker compose exec postgres psql -U cyber_range cyber_range

# Worker shell
docker compose exec worker bash
```

### Rebuild Images
```bash
# Rebuild without cache
docker compose build --no-cache

# Rebuild specific service
docker compose build --no-cache api
docker compose up -d api
```

### Reset Everything
```bash
# Stop and remove everything
docker compose down

# Remove volumes too (WARNING: deletes data)
docker compose down -v

# Fresh start
docker compose build
docker compose up -d
```

## 🧪 Testing Commands

### Run Specific Test File
```bash
docker compose exec api pytest tests/test_health.py -v
```

### Test with Coverage
```bash
docker compose exec api pytest --cov=src --cov-report=html
# Open htmlcov/index.html in browser
```

### Run Integration Tests Only
```bash
docker compose exec api pytest -m integration
```

### Run Async Tests
```bash
docker compose exec api pytest -m asyncio
```

## 🗄️ Database Commands

### Create Tables from Models
```bash
# Manually (if migrations not working)
docker compose exec api python -c "
from src.db.database import engine, Base
import asyncio

async def create_tables():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

asyncio.run(create_tables())
"
```

### Seed Initial Data
```bash
docker compose exec api python -m src.cli.seed_data
```

### Query Database
```bash
docker compose exec postgres psql -U cyber_range cyber_range

# Some useful queries:
SELECT * FROM users;
SELECT * FROM scenarios;
SELECT * FROM roles;
\dt                          # List all tables
\d users                     # Describe users table
\q                           # Quit
```

### Backup Database
```bash
docker compose exec postgres pg_dump -U cyber_range cyber_range > backup.sql
```

### Restore Database
```bash
docker compose exec postgres psql -U cyber_range cyber_range < backup.sql
```

## 🌐 API Testing

### Using curl
```bash
# Health check
curl http://localhost:8000/health

# Get scenarios
curl http://localhost:8000/api/v1/scenarios

# Get specific scenario
curl http://localhost:8000/api/v1/scenarios/1

# Launch lab (POST)
curl -X POST http://localhost:8000/api/v1/scenarios/1/launch \
  -H "Content-Type: application/json" \
  -d '{"scenario_id": 1}'

# Get labs
curl http://localhost:8000/api/v1/labs

# API docs
curl http://localhost:8000/docs
```

### Using Python
```bash
docker compose exec api python

# Then in Python:
import httpx
client = httpx.Client(base_url="http://localhost:8000")
response = client.get("/api/v1/scenarios")
print(response.json())
```

### Interactive API Documentation
```
http://localhost:8000/docs
```

## 🔍 Debugging

### Check Container Health
```bash
docker compose ps
# Should show: healthy, starting, or unhealthy status
```

### View Environment Variables
```bash
docker compose exec api env | grep -i oidc
docker compose exec api env | grep -i netbird
```

### Test Database Connection
```bash
docker compose exec api python -c "
import asyncpg
import asyncio

async def test():
    conn = await asyncpg.connect('postgresql://cyber_range:changeme@postgres:5432/cyber_range')
    result = await conn.fetchval('SELECT 1')
    print(f'Database test: {result}')
    await conn.close()

asyncio.run(test())
"
```

### Check Port Availability
```bash
# See what's running on port 8000
lsof -i :8000

# Or using netstat
netstat -tlnp | grep 8000
```

## 📊 Development Workflow

### 1. Make Code Changes
```bash
# Edit file in src/services/auth_service.py
# (Changes auto-reload due to uvicorn --reload)
```

### 2. Run Tests
```bash
docker compose exec api pytest tests/test_auth.py -v
```

### 3. Check Quality
```bash
docker compose exec api black src/services/auth_service.py
docker compose exec api mypy src/services/auth_service.py
```

### 4. View Changes
```bash
# Check logs for any issues
docker compose logs api
```

### 5. Commit
```bash
git add src/services/auth_service.py
git commit -m "feat: add user role checking"
```

## 🐛 Common Issues & Fixes

### Port Already in Use
```bash
# Kill process on port
kill -9 $(lsof -t -i :8000)

# Or use different port in docker-compose.yml
# Change "8000:8000" to "8001:8000"
```

### Database Connection Refused
```bash
# Restart database
docker compose restart postgres

# Check if postgres is ready
docker compose logs postgres | grep "database system is ready"
```

### API Won't Start
```bash
# Check logs
docker compose logs api

# Rebuild and restart
docker compose build --no-cache api
docker compose up -d api
```

### Out of Disk Space
```bash
# Clean up Docker
docker system prune -a

# Remove specific images
docker rmi cyber-range-api:latest
```

## 📝 Useful Patterns

### Access Database in Code
```python
from src.db.database import async_session_maker
from src.models.database import User

async def get_users():
    async with async_session_maker() as session:
        result = await session.execute(select(User))
        return result.scalars().all()
```

### Create Service
```python
from src.services.auth_service import AuthService
from src.db.database import async_session_maker

async def my_function():
    async with async_session_maker() as session:
        auth_service = AuthService(session)
        user = await auth_service.get_or_create_user(...)
```

### Add Route
```python
from fastapi import APIRouter
from src.db.database import get_db_session

router = APIRouter(prefix="/api/v1/myfeature", tags=["my-feature"])

@router.get("/items")
async def list_items(db = Depends(get_db_session)):
    # Your code here
    return []
```

### Write Test
```python
import pytest
from httpx import AsyncClient

@pytest.mark.asyncio
async def test_my_endpoint(client):
    response = await client.get("/api/v1/myfeature/items")
    assert response.status_code == 200
```

## 🎓 Learning Resources

- `docs/architecture/DESIGN.md` - System architecture
- `docs/api/ENDPOINTS.md` - API reference
- `docs/runbooks/DEVELOPMENT.md` - Full development guide
- `CONTRIBUTING.md` - Code standards

## Keyboard Shortcuts

In `docker compose logs`:
- `Ctrl+C` - Exit logs
- `Scroll up` - See older logs

In PostgreSQL shell:
- `\q` - Quit
- `\dt` - List tables
- `\d tablename` - Describe table
- `Ctrl+D` - Exit

---

**Pro Tip**: Pipe logs to file for later review:
```bash
docker compose logs api > api.log
cat api.log | grep ERROR
```
