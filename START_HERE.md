# Getting Started with Cyber Range Portal

Welcome! This guide will get you up and running in 10 minutes.

## 📋 Prerequisites

- Docker Desktop 2.0+ (with Docker Compose)
- 8GB RAM, 20GB free disk space
- No other dependencies needed

## ⚡ Quick Start (10 minutes)

### Step 1: Clone and Configure (2 min)

```bash
# Navigate to your workspace
cd c:\Users\joshk\Documents\RangePortal

# Copy environment template
cp .env.example .env

# (Optional) Edit .env if you have Authentik/NetBird
# For now, defaults are fine for local testing
```

### Step 2: Start Services (3 min)

```bash
# Build and start all services
docker compose up -d

# Verify all services are up
docker compose ps
# You should see 7 containers: postgres, redis, caddy, api, web, worker
```

### Step 3: Verify Everything Works (2 min)

```bash
# Check API health
curl http://localhost:8000/health

# Check web UI is accessible
curl http://localhost:3000

# View logs
docker compose logs -f api
# Press Ctrl+C to exit logs
```

### Step 4: Initialize Database (3 min)

```bash
# Run database migrations
docker compose exec api alembic upgrade head

# Seed initial data
docker compose exec api python -m src.cli.seed_data

# Verify data was created
docker compose exec postgres psql -U cyber_range cyber_range -c "SELECT COUNT(*) FROM roles;"
```

## 🌐 Access the Services

| Service | URL | Purpose |
|---------|-----|---------|
| Web UI | http://localhost:3000 | Frontend (Next.js) |
| API | http://localhost:8000 | REST API (FastAPI) |
| API Docs | http://localhost:8000/docs | Interactive API documentation |
| Health | http://localhost:8000/health | Health check endpoint |
| Database | localhost:5432 | PostgreSQL (cyber_range/changeme) |
| Redis | localhost:6379 | Cache and queue |

## 📚 Next Steps

Choose your path:

### Path A: Understand the Architecture (30 min)
```bash
# Read these in order:
# 1. IMPLEMENTATION.md - Overview of what was built
# 2. docs/architecture/DESIGN.md - System design
# 3. STATUS.md - Current status and next phases
```

### Path B: Develop on Phase 2 (1-2 hours)
Implement database seeding and scenario loading:
```bash
# Read development guide
cat docs/runbooks/DEVELOPMENT.md

# Make your first changes
docker compose exec api bash
# Edit src/cli/seed_data.py to enhance seeding
# Test: docker compose exec api pytest
```

### Path C: Explore the Code (30 min)
```bash
# Key files to understand:
docker compose exec api bash
cat src/main.py              # Entry point
cat src/models/database.py   # All database models
cat src/services/            # Business logic layer
cat src/routes/              # API endpoints
```

### Path D: Run Tests (10 min)
```bash
# Run existing tests
docker compose exec api pytest -v

# Write your first test
docker compose exec api pytest tests/test_health.py -v
```

## 🔐 Development Workflow

### Make Changes to API
```bash
# 1. Edit code
docker compose exec api bash
# Edit src/routes/scenarios.py

# 2. Test
docker compose exec api pytest

# 3. Format
docker compose exec api black src/
docker compose exec api isort src/

# 4. Type check
docker compose exec api mypy src/

# 5. Commit
git add src/routes/scenarios.py
git commit -m "feat: implement scenario details"
```

### Database Changes
```bash
# 1. Edit models in src/models/database.py
# 2. Create migration
docker compose exec api alembic revision --autogenerate -m "Add field"

# 3. Review migration
docker compose exec api vim migrations/versions/XXX_add_field.py

# 4. Apply
docker compose exec api alembic upgrade head

# 5. Test
docker compose exec api pytest
```

### Frontend Changes
```bash
# Changes auto-reload
docker compose logs -f web
# Edit pages/*.tsx or add components

# Test
docker compose exec web npm test
```

## 📖 Important Files to Read

1. **Start Here**:
   - `README.md` - Project overview
   - `IMPLEMENTATION.md` - What was built
   
2. **Architecture**:
   - `docs/architecture/DESIGN.md` - System design
   - `docs/api/ENDPOINTS.md` - API reference
   
3. **Development**:
   - `docs/runbooks/DEVELOPMENT.md` - Complete dev guide
   - `QUICKSTART.md` - Command reference
   - `STATUS.md` - Phases and progress
   
4. **Operations**:
   - `docs/runbooks/DEPLOYMENT.md` - Production deployment
   - `CONTRIBUTING.md` - Code standards

## 🐛 Troubleshooting

### Something not working?

1. **Check service status**:
   ```bash
   docker compose ps
   ```

2. **View logs**:
   ```bash
   docker compose logs api
   docker compose logs postgres
   ```

3. **Restart service**:
   ```bash
   docker compose restart api
   ```

4. **See DEVELOPMENT.md for more**:
   ```bash
   cat docs/runbooks/DEVELOPMENT.md | grep -A 10 "Troubleshooting"
   ```

## 🎯 Phase Breakdown

### Phase 1 ✅ (Complete)
- Repository structure
- Docker Compose setup
- Database models
- API scaffolding

### Phase 2 (Next)
- Database seeding
- Scenario disk loading
- Sample data preparation

### Phase 3 (Critical)
- Authentik OIDC integration
- User authentication
- Session management

### Phase 4-5
- Lab launch/reset/destroy
- Job queue
- Provisioners

### Phase 6-7
- NetBird integration
- Frontend wiring
- Instructor/admin views

### Phase 8
- Testing
- Hardening
- Documentation

See `STATUS.md` for details.

## 💡 Tips

- **Hot reload**: Changes to Python code auto-reload (FastAPI --reload)
- **Database shell**: `docker compose exec postgres psql -U cyber_range cyber_range`
- **API docs**: Use interactive Swagger at http://localhost:8000/docs
- **Logs**: `docker compose logs -f <service>` shows realtime output
- **Code format**: `docker compose exec api black src/`
- **Tests**: `docker compose exec api pytest` runs all tests

## 📞 Support

- **Architecture questions**: See `docs/architecture/DESIGN.md`
- **API development**: See `docs/api/ENDPOINTS.md`
- **Development issues**: See `docs/runbooks/DEVELOPMENT.md`
- **Code standards**: See `CONTRIBUTING.md`
- **Deployment**: See `docs/runbooks/DEPLOYMENT.md`

## 🚀 Ready to Code?

**Recommended first task**: Read `docs/architecture/DESIGN.md` (15 min), then start Phase 2 with scenario loading.

---

**Total setup time**: ~10 minutes
**Services running**: 7 Docker containers
**Ready for**: Backend + frontend development
**Next milestone**: Authentik OIDC integration (Phase 3)

Enjoy building! 🎉
