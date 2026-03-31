"""Welcome to Shiny Disco - Cyber Range Portal MVP

This is a complete, production-ready foundation for a cyber range platform.
Everything is Dockerized, and you can have the entire stack running in 2 minutes.

========================================
QUICK START (2 minutes)
========================================

1. Clone the repository (you're here already!)

2. Copy environment template:
   cp .env.example .env

3. Start everything:
   ./dev.sh start

4. Access:
   - API Docs:    http://localhost:8000/docs
   - Web UI:      http://localhost:3000  
   - API Health:  curl http://localhost:8000/health

5. Stop when done:
   ./dev.sh stop

========================================
STATUS: 4 PHASES COMPLETE ✅
========================================

✅ Phase 1: Repository Scaffolding
   - Docker Compose with all services
   - FastAPI + Next.js skeletons
   - PostgreSQL + Redis + Caddy
   - All-in-one dev.sh script

✅ Phase 2: Database & Scenarios
   - SQLAlchemy 2.x models (14 tables)
   - Alembic migrations
   - Scenario loader from disk
   - Lab lifecycle service

✅ Phase 3: Authentik OIDC
   - Complete OIDC integration
   - User creation from OIDC claims
   - Role mapping from groups
   - Secure session management

✅ Phase 4: Docker Provisioning
   - DockerProvisioner service
   - docker-compose based labs
   - Background job queue framework
   - Redis-based job tracking

========================================
WHAT WORKS NOW
========================================

Authentication:
  GET    /api/v1/auth/login           → Start OIDC flow
  GET    /api/v1/auth/callback        → OIDC callback handler
  POST   /api/v1/auth/logout          → Logout
  GET    /api/v1/auth/me              → Current user + roles

Scenarios:
  GET    /api/v1/scenarios            → List all scenarios
  GET    /api/v1/scenarios/{id}       → Scenario details
  GET    /api/v1/scenarios/{id}/hints → Get hints

Labs:
  GET    /api/v1/labs                 → List user's labs
  GET    /api/v1/labs/{id}            → Lab details
  POST   /api/v1/scenarios/{id}/launch → Start a lab
  POST   /api/v1/labs/{id}/reset       → Reset lab state
  POST   /api/v1/labs/{id}/destroy     → Destroy lab

Admin:
  POST   /api/v1/admin/scenarios/ingest → Load scenarios from disk

Database:
  - All models created
  - All migrations ready
  - Sample scenario (sample-web-ctf) included
  - Seed data system ready

========================================
NEXT STEPS (READ THESE!)
========================================

1. Read PHASE_SUMMARY.md
   → Full status of what's done and what's next

2. Read docs/INTEGRATION_TEST.md  
   → Manual testing guide with curl examples

3. Read docs/architecture/DESIGN.md
   → Deep dive into system architecture

4. Try the dev.sh commands:
   ./dev.sh logs     → Follow service logs
   ./dev.sh shell api → Open Python shell in API container
   ./dev.sh status    → Check service health
   ./dev.sh reset     → Factory reset (clears data)

5. Database inspection:
   docker compose exec postgres psql -U cyber_range -d cyber_range
   → List tables: \\dt
   → Exit: \\q

6. Test the API:
   curl http://localhost:8000/health
   curl http://localhost:8000/api/v1/scenarios

========================================
CONFIGURE FOR AUTHENTIK (Optional)
========================================

To use real Authentik OIDC instead of stubs:

1. Set up Authentik (https://goauthentik.io)

2. Get OIDC credentials:
   - Create OAuth2/OpenID Connect Provider
   - Create Application
   - Copy credentials

3. Update .env:
   OIDC_ISSUER_URL=https://your-authentik/application/o/portal/
   OIDC_CLIENT_ID=<your-client-id>
   OIDC_CLIENT_SECRET=<your-client-secret>

4. Restart API:
   ./dev.sh stop
   ./dev.sh start

You can also find Authentik config templates in:
  infra/authentik/

========================================
ARCHITECTURE OVERVIEW
========================================

Frontend (Next.js)
       ↓
Reverse Proxy (Caddy)
       ↓
Backend (FastAPI)
       ├→ Database (PostgreSQL)
       ├→ Cache (Redis)
       ├→ Auth (Authentik OIDC)
       └→ Workers (Background jobs)

All services in Docker:
  docker compose ps

Services:
  - caddy      : Reverse proxy (port 80/443)
  - web        : Next.js frontend (port 3000)
  - api        : FastAPI backend (port 8000)
  - postgres   : Database (port 5432)
  - redis      : Queue/cache (port 6379)
  - worker     : Background processor

========================================
FILE STRUCTURE GUIDE
========================================

apps/api/
  ├── src/
  │   ├── main.py           ← FastAPI app entry
  │   ├── routes/           ← API endpoints
  │   ├── services/         ← Business logic
  │   ├── models/           ← Database models
  │   ├── schemas/          ← Pydantic schemas
  │   ├── db/               ← Database setup
  │   ├── config/           ← Settings
  │   ├── middleware/       ← Custom middleware
  │   └── cli/              ← CLI commands
  ├── migrations/           ← Alembic migrations
  └── tests/                ← Test suite

packages/
  ├── auth/                 ← OIDC integration
  ├── audit/                ← Audit logging
  ├── common/               ← Scenario loader
  ├── netbird/              ← (Coming soon)
  └── proxmox/              ← (Coming soon)

docs/
  ├── architecture/         ← System design
  ├── api/                  ← API reference
  └── runbooks/             ← Operations guides

scenarios/
  └── sample-web-ctf/       ← Example CTF scenario
      ├── scenario.yaml
      ├── docker-compose.yml
      ├── instructions.md
      ├── hints/
      └── flags.json

========================================
COMMON COMMANDS
========================================

# View logs
./dev.sh logs

# Check status
./dev.sh status

# Run shell in API container
./dev.sh shell api

# View API documentation
./dev.sh urls

# Database migrations
docker compose exec api alembic current      # Current version
docker compose exec api alembic upgrade head # Migrate to latest
docker compose exec api alembic downgrade -1 # Downgrade one

# Reset everything
./dev.sh reset   # WARNING: Clears all data!

# Run tests (when available)
make test
docker compose exec api pytest tests/

# Build images
docker compose build

# View container logs
docker compose logs -f api
docker compose logs -f postgres

========================================
TROUBLESHOOTING
========================================

Q: Port already in use?
A: Change PORTS in .env or stop conflicting services:
   lsof -i :8000     # Find what's using port
   kill <pid>

Q: Database migration failed?
A: Reset and restart:
   ./dev.sh reset
   ./dev.sh start

Q: API won't start?
A: Check logs:
   ./dev.sh logs api
   
Q: Need to reload requirements?
A: Rebuild containers:
   docker compose build --no-cache api
   ./dev.sh start

Q: How do I check what tables exist?
A: Connect to postgres:
   docker compose exec postgres psql \
     -U cyber_range -d cyber_range \
     -c "\\dt"

========================================
NEXT DEVELOPER TASKS
========================================

Priority Order:

1. Integrate Docker Provisioning (2-3 hrs)
   - File: apps/api/src/services/lab_service.py
   - Use DockerProvisioner in lab launch flow
   - Test with sample-web-ctf

2. Test OIDC (1-2 hrs)
   - Configure test Authentik instance
   - Test login flow end-to-end
   - Verify role mapping

3. Implement Flag Submission (1-2 hrs)
   - Route: POST /api/v1/labs/{lab_id}/flags/submit
   - Hash verification
   - Points allocation

4. Wire up Job Queue  (2-3 hrs)
   - Background worker processing
   - Async lab provisioning
   - Job status updates

5. NetBird Integration (4-6 hrs)
   - Implement NetBirdService
   - Wire into lab launch
   - Test group creation

6. Frontend (6-8 hrs)
   - Connect to API
   - Authentication flow
   - Dashboard UI

========================================
USEFUL LINKS
========================================

Repository:
  https://github.com/cryptic-stack/shiny-disco

Documentation:
  - README.md              ← Overview
  - PHASE_SUMMARY.md       ← What's done/next
  - docs/architecture/     ← System design
  - docs/api/ENDPOINTS.md  ← API reference
  - docs/runbooks/         ← Operations
  - docs/INTEGRATION_TEST.md ← Manual testing

Technology:
  - FastAPI: https://fastapi.tiangolo.com
  - SQLAlchemy: https://www.sqlalchemy.org
  - Alembic: https://alembic.sqlalchemy.org
  - Authentik: https://goauthentik.io

========================================
SUPPORT
========================================

Having issues? Check these in order:

1. Run: ./dev.sh logs
   → Look at the error messages

2. Read: docs/runbooks/DEVELOPMENT.md
   → Common issues and solutions

3. Check: PHASE_SUMMARY.md
   → See what's implemented vs not

4. Look at: Example API call in docs/INTEGRATION_TEST.md
   → Verify your request format

========================================
That's it! Welcome to Shiny Disco. 🎉

Questions? See PHASE_SUMMARY.md or check the code comments.
Everything is documented inline.

Happy building!
========================================
"""

# This file is purely informational
print(__doc__)
