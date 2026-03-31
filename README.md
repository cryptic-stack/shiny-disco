# Cyber Range Portal

A Docker-first, enterprise-grade cyber range platform for managing isolated cybersecurity labs with Authentik SSO, NetBird overlay networking, and modular provisioning support.

## Overview

The Cyber Range Portal provides a complete control plane for managing cybersecurity training labs with:

- **Authentication & Authorization**: Authentik OIDC integration with role-based access control
- **Secure Networking**: NetBird overlay network for controlled lab access
- **Flexible Provisioning**: Docker and Proxmox support for lab deployment
- **Comprehensive Auditing**: Full audit trail of all user actions and system events
- **Instructor Tools**: Lab management, hints, and team progress tracking
- **Clean Architecture**: Modular, testable, enterprise-ready codebase

## Quick Start

### Prerequisites

- Docker & Docker Compose 2.0+
- Git
- No other host dependencies required

### Setup

1. **Clone and configure**:
   ```bash
   git clone https://github.com/cryptic-stack/shiny-disco.git cyber-range-portal
   cd cyber-range-portal
   cp .env.example .env
   # Edit .env with your Authentik and NetBird credentials
   ```

2. **Start the stack**:
   ```bash
   docker compose up -d
   ```

3. **Initialize database**:
   ```bash
   docker compose exec api alembic upgrade head
   docker compose exec api python -m src.cli.seed_data
   ```

4. **Access the portal**:
   - Web UI: http://localhost:3000
   - API: http://localhost:8000
   - API Docs: http://localhost:8000/docs

### Development Workflow

```bash
# View logs
docker compose logs -f api

# Connect to database
docker compose exec postgres psql -U cyber_range cyber_range

# Run tests
docker compose exec api pytest

# Format code
docker compose exec api black src/
docker compose exec api isort src/
docker compose exec api flake8 src/
```

## Architecture

### Repository Structure

```
cyber-range-portal/
├── apps/
│   ├── web/                    # Next.js frontend
│   ├── api/                    # FastAPI backend
│   └── worker/                 # Background job worker
├── packages/
│   ├── common/                 # Shared types, constants, helpers
│   ├── auth/                   # Authentik/OIDC logic
│   ├── netbird/                # NetBird API client
│   ├── proxmox/                # Proxmox integration
│   ├── dockerlabs/             # Docker lab provisioning
│   ├── scoring/                # Flags, hints, scoring
│   └── audit/                  # Audit event helpers
├── infra/
│   ├── docker/compose/         # Docker Compose configs
│   ├── reverse-proxy/          # Caddy configuration
│   ├── authentik/              # Authentik config (optional)
│   └── netbird/                # NetBird config (optional)
├── scenarios/
│   ├── sample-web-ctf/         # Example CTF scenario
│   └── sample-ad-lab/          # Example AD lab scenario
├── docs/
└── docker-compose.yml
```

### Technology Stack

**Frontend**:
- Next.js 14+
- TypeScript
- React
- Tailwind CSS + shadcn/ui

**Backend**:
- FastAPI
- SQLAlchemy 2.x
- Pydantic v2
- Alembic
- Celery / RQ for async jobs

**Infrastructure**:
- PostgreSQL 15
- Redis 7
- Docker / Docker Compose
- Caddy reverse proxy

**Integrations**:
- Authentik (OIDC)
- NetBird Management API
- Proxmox API
- Docker Engine API

## Development Phases

### Phase 1: Foundation ✓
- [x] Repository scaffolding
- [x] Docker Compose wiring
- [x] FastAPI & Next.js bootstraps
- [x] Database setup

### Phase 2: Models & Data
- [ ] Database models (users, labs, scenarios, etc.)
- [ ] Alembic migrations
- [ ] Scenario disk ingestion

### Phase 3: Authentication
- [ ] Authentik OIDC integration
- [ ] User creation and role mapping
- [ ] Session handling

### Phase 4: Core APIs
- [ ] Scenarios API and UI
- [ ] Labs API
- [ ] Audit system

### Phase 5: Provisioning
- [ ] Docker Provisioner
- [ ] Background job queue
- [ ] Lab lifecycle (launch/reset/destroy)

### Phase 6: NetBird Integration
- [ ] NetBirdService
- [ ] Lab-to-group mapping
- [ ] Access state UI

### Phase 7: Advanced Features
- [ ] Hints and flags
- [ ] Instructor views
- [ ] Admin audit UI

### Phase 8: Testing & Polish
- [ ] Test suite
- [ ] Cleanup jobs
- [ ] Documentation

## Configuration

### Environment Variables

See `.env.example` for all available configuration options. Key variables:

```bash
# App identity
APP_ENV=development
APP_URL=http://localhost:3000
API_URL=http://localhost:8000

# Database
POSTGRES_HOST=postgres
POSTGRES_DB=cyber_range
POSTGRES_USER=cyber_range
POSTGRES_PASSWORD=changeme

# OIDC/Authentik
OIDC_ISSUER_URL=https://auth.localhost/application/o/cyber-range/
OIDC_CLIENT_ID=cyber-range-portal
OIDC_CLIENT_SECRET=secret

# NetBird
NETBIRD_API_URL=https://netbird.localhost/api
NETBIRD_TOKEN=your_token

# Roles
ROLE_MAP_ADMIN=range-admin
ROLE_MAP_INSTRUCTOR=instructor
ROLE_MAP_STUDENT=student
```

## API Endpoints

### Authentication
- `GET /api/v1/auth/login` - Initiate OIDC login
- `GET /api/v1/auth/callback` - OIDC callback handler
- `POST /api/v1/auth/logout` - Logout
- `GET /api/v1/me` - Current user info

### Scenarios
- `GET /api/v1/scenarios` - List scenarios
- `GET /api/v1/scenarios/{scenario_id}` - Scenario details

### Labs
- `GET /api/v1/labs` - List labs
- `GET /api/v1/labs/{lab_id}` - Lab details
- `POST /api/v1/scenarios/{scenario_id}/launch` - Launch lab
- `POST /api/v1/labs/{lab_id}/reset` - Reset lab
- `POST /api/v1/labs/{lab_id}/destroy` - Destroy lab

### Flags & Hints
- `GET /api/v1/labs/{lab_id}/hints` - Get hints
- `POST /api/v1/labs/{lab_id}/flags/submit` - Submit flag

### Instructor
- `GET /api/v1/instructor/labs` - View all active labs
- `POST /api/v1/instructor/labs/{lab_id}/hint` - Inject hint
- `POST /api/v1/instructor/labs/{lab_id}/reset` - Reset lab

### Admin
- `GET /api/v1/admin/users` - List users
- `GET /api/v1/admin/audit` - View audit log
- `POST /api/v1/admin/netbird/sync` - Force NetBird sync
- `POST /api/v1/admin/scenarios` - Create scenario

## Database Model

### Core Entities

**Users**
- OIDC subject mapping
- Email, display name
- Role assignments
- Last login tracking

**Scenarios**
- Versioned lab definitions
- Difficulty levels
- Multiple provisioner types support
- NetBird policy templates

**Labs**
- Active lab instances
- Status tracking
- Team/owner assignment
- Resource tracking

**Audit Events**
- User actions
- Lab lifecycle events
- Admin operations
- Structured metadata

See `packages/common/models.py` for full schema.

## Scenario Format

Scenarios are defined as disk-based bundles:

```
scenarios/sample-web-ctf/
├── scenario.yaml          # Metadata & configuration
├── docker-compose.yml     # Lab infrastructure
├── instructions.md        # User-facing instructions
├── hints/
│   ├── 01.md
│   └── 02.md
├── flags.json            # Flag definitions
└── assets/               # Optional lab files
```

Example `scenario.yaml`:

```yaml
slug: sample-web-ctf
title: Vulnerable Web Application CTF
description: Exploit common web vulnerabilities
difficulty: beginner
launch_type: docker
estimated_minutes: 60
tags: [web, ctf, owasp]
netbird_policy_template: default-student-access
ttl_minutes: 480
```

## Testing

### Run Tests

```bash
# Backend tests
docker compose exec api pytest

# Frontend tests
docker compose exec web npm test

# Integration tests
docker compose exec api pytest --integration
```

### Test Coverage

Target coverage: >80% on core modules
- Auth flows
- API endpoints
- Role-based access
- Scenario ingestion
- Audit logging

## Deployment

### Production Considerations

- Enable HTTPS with real certificates
- Use strong session secrets
- Configure proper CORS origins
- Enable security headers
- Set up log aggregation
- Configure database backups
- Use managed NetBird/Authentik (SaaS)
- Scale horizontally with load balancer
- Use persistent volumes for data

See `docs/runbooks/` for operational guides.

## Contributing

### Code Standards

- Use typed Python (mypy)
- Keep service layer separate from route layer
- Use dependency injection
- Keep external integrations behind interfaces
- Use structured logging
- Prefer composition over inheritance

### Development Setup

```bash
# Install dev dependencies
docker compose exec api pip install -r requirements-dev.txt

# Code formatting
docker compose exec api black src/
docker compose exec api isort src/
docker compose exec api flake8 src/

# Type checking
docker compose exec api mypy src/
```

## Troubleshooting

### Common Issues

**Database connection errors**:
```bash
docker compose logs postgres
docker compose exec postgres pg_isready -U cyber_range
```

**Redis connection errors**:
```bash
docker compose logs redis
docker compose exec redis redis-cli ping
```

**OIDC callback not working**:
- Verify OIDC_REDIRECT_URI matches Authentik configuration
- Check OIDC_CLIENT_ID and OIDC_CLIENT_SECRET
- Review auth service logs: `docker compose logs api`

**Lab provisioning failures**:
- Check worker logs: `docker compose logs worker`
- Verify Docker socket is mounted
- Check scenarios directory permissions

## License

MIT

## Support

For issues, questions, and discussions, see the documentation in `docs/`.
