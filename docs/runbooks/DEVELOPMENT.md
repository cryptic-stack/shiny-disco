# Running the Platform

## Prerequisites

- Docker Desktop 2.0+ (with Docker Compose)
- Git
- No other dependencies required

## Quick Start

### 1. Clone and Setup

```bash
git clone https://github.com/cryptic-stack/shiny-disco.git cyber-range-portal
cd cyber-range-portal
cp .env.example .env
```

### 2. Configure Environment

Edit `.env` with your settings. At minimum:

```bash
# For local testing without external services:
OIDC_ISSUER_URL=https://auth.localhost:9443/application/o/cyber-range/
OIDC_CLIENT_ID=cyber-range-portal
OIDC_CLIENT_SECRET=test-secret-change-me

NETBIRD_API_URL=https://netbird.localhost:8443/api
NETBIRD_TOKEN=test-netbird-token
```

### 3. Start Services

```bash
# Start all containers
docker compose up -d

# Watch logs
docker compose logs -f api

# Check health
curl http://localhost:8000/health
```

### 4. Initialize Database

```bash
# Run migrations
docker compose exec api alembic upgrade head

# Seed initial data (create roles, sample scenarios)
docker compose exec api python -m src.cli.seed_data
```

### 5. Access Services

- **Web UI**: http://localhost:3000
- **API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs
- **PostgreSQL**: localhost:5432 (cyber_range/changeme)
- **Redis**: localhost:6379

## Dev Workflow

### Access Container Shell

```bash
# API container
docker compose exec api bash

# Web container
docker compose exec web bash

# Database
docker compose exec postgres psql -U cyber_range cyber_range
```

### View Logs

```bash
# All services
docker compose logs -f

# Specific service
docker compose logs -f api
docker compose logs -f worker
docker compose logs -f postgres

# Last 100 lines, follow
docker compose logs -f -n 100
```

### Run Tests

```bash
# Backend tests
docker compose exec api pytest

# With coverage
docker compose exec api pytest --cov=src

# Specific test
docker compose exec api pytest tests/test_auth.py -v
```

### Code Formatting

```bash
# Auto-format
docker compose exec api black src/

# Sort imports
docker compose exec api isort src/

# Lint
docker compose exec api flake8 src/

# Type checking
docker compose exec api mypy src/
```

### Database Management

```bash
# Create migration
docker compose exec api alembic revision --autogenerate -m "Add user table"

# View migration status
docker compose exec api alembic current

# Downgrade one migration
docker compose exec api alembic downgrade -1

# Reset database (warning: deletes all data)
docker compose exec postgres psql -U cyber_range cyber_range -c "DROP SCHEMA public CASCADE; CREATE SCHEMA public;"
docker compose exec api alembic upgrade head
```

## Troubleshooting

### Port Already in Use

If port 3000, 8000, 5432, or 6379 is already in use:

```bash
# Edit docker-compose.yml and change the host port
# E.g., "3001:3000" instead of "3000:3000"
```

### Database Connection Errors

```bash
# Check PostgreSQL container
docker compose logs postgres

# Test connection
docker compose exec postgres psql -U cyber_range -h localhost cyber_range

# Restart database
docker compose down postgres
docker compose up postgres
```

### API Startup Errors

```bash
# Check API logs
docker compose logs api

# Restart API
docker compose restart api

# Rebuild API image
docker compose build --no-cache api
docker compose up api
```

### Redis Connection Issues

```bash
# Test Redis connection
docker compose exec redis redis-cli ping

# Check Redis logs
docker compose logs redis
```

### Frontend Build Failures

```bash
# Clear Next.js cache
docker compose exec web rm -rf .next

# Rebuild frontend
docker compose build --no-cache web
docker compose up web
```

## Development Tips

### Hot Reload

- **Backend API**: FastAPI automatically reloads on code changes (when using `--reload`)
- **Frontend**: Next.js automatically reloads on code changes

### Database Inspection

```bash
# Connect to database
docker compose exec postgres psql -U cyber_range cyber_range

# List tables
\dt

# View table structure
\d users

# Query data
SELECT * FROM users LIMIT 10;

# Exit
\q
```

### Testing OIDC Locally

If you don't have Authentik running:

1. Use the mock OIDC endpoint in `.env.example`
2. Or create a simple test user in the database:

```bash
docker compose exec api python -c "
from sqlalchemy import select
from src.db.database import async_session_maker
from src.models.database import User, Role, UserRole
import asyncio

async def create_test_user():
    async with async_session_maker() as session:
        # Get admin role
        role = await session.execute(select(Role).where(Role.name == 'admin'))
        admin_role = role.scalar_one_or_none()
        
        # Create user
        user = User(
            oidc_sub='test-user-123',
            email='admin@example.com',
            display_name='Test Admin'
        )
        session.add(user)
        await session.flush()
        
        # Assign role
        user_role = UserRole(user_id=user.id, role_id=admin_role.id)
        session.add(user_role)
        await session.commit()
        print(f'Created user: {user.email}')

asyncio.run(create_test_user())
"
```

## Production Considerations

See `docs/runbooks/DEPLOYMENT.md` for production deployment guide.

Key differences from development:
- Use real HTTPS certificates
- Use managed PostgreSQL and Redis services
- Use external Authentik and NetBird instances
- Configure proper secret management
- Set up log aggregation
- Configure health checks and monitoring
- Use load balancer (e.g., AWS ALB, nginx)
