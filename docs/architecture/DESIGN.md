# Architecture Overview

## System Design

The Cyber Range Portal follows a microservices-inspired architecture with a clear separation of concerns:

### Core Components

1. **Frontend (Next.js)**
   - TypeScript-based SPA
   - Responsive Tailwind CSS UI
   - Handles authentication redirects
   - Displays scenarios, labs, and audit trails

2. **API (FastAPI)**
   - RESTful API adhering to OpenAPI spec
   - Async/await patterns for high performance
   - SQLAlchemy ORM with Alembic migrations
   - Dependency injection for testability

3. **Worker (Python)**
   - Background job processing
   - Lab provisioning orchestration
   - NetBird sync operations
   - Database cleanup tasks

4. **Databases**
   - PostgreSQL for persistent application state
   - Redis for caching and job queue

5. **Infrastructure**
   - Caddy reverse proxy for local development
   - Docker Compose for container orchestration
   - Docker socket mounting for lab provisioning

## Data Flow

### Lab Launch Flow

```
User (Web UI)
    ↓
POST /api/v1/scenarios/{id}/launch
    ↓
API Handler (role check, validation)
    ↓
DB: Create Lab record (status=pending)
    ↓
Audit: Log launch event
    ↓
Queue: Enqueue provisioning job
    ↓
Worker: Execute provisioning
    ↓
DockerProvisioner: Create containers
    ↓
NetBirdService: Create group + policy
    ↓
DB: Update Lab (status=active, group_name)
    ↓
Web UI: Polls /api/v1/labs/{id} → shows active lab
```

### Authentication Flow

```
User clicks "Login"
    ↓
Web: Redirects to /api/v1/auth/login
    ↓
API: Issues OAuth2 redirect to Authentik
    ↓
Authentik: User authenticates
    ↓
Authentik: Redirects back to /api/v1/auth/callback with code
    ↓
API: Exchanges code for ID token
    ↓
API: Creates/updates User record from OIDC claims
    ↓
API: Maps Authentik groups to local roles
    ↓
API: Sets secure HTTP-only session cookie
    ↓
Web: Session cookie is set, can now access protected resources
```

## Module Organization

### `apps/api`
- `config/` - Settings and configuration
- `models/` - SQLAlchemy ORM models
- `schemas/` - Pydantic request/response schemas
- `routes/` - API endpoint handlers
- `services/` - Business logic (auth, netbird, provisioning, audit)
- `middleware/` - Dependency injection and middleware
- `utils/` - Helper functions

### `apps/web`
- `pages/` - Next.js page routes
- `components/` - React components (future)
- `styles/` - Tailwind CSS configuration
- `lib/` - Utility functions

### `apps/worker`
- `worker/` - Job queue and background tasks
- `config/` - Worker configuration

## Design Principles

1. **Separation of Concerns**
   - API only handles HTTP and orchestration
   - Services handle business logic
   - Web frontend is stateless except for auth cookie

2. **Testability**
   - Dependency injection throughout
   - Service layer separated from routes
   - Easy to mock external services

3. **Scalability**
   - Stateless containers (except shared session)
   - Redis-backed job queue
   - Load-balancer friendly

4. **Security**
   - Role-based access control at every endpoint
   - Audit logging for compliance
   - Secure OIDC integration
   - No hardcoded secrets in code

## Future Extensibility

The architecture supports future enhancements:

- **Multi-tenancy**: Added to models without changes to core logic
- **Billing**: Separate service for resource accounting
- **Kubernetes**: Replace Docker Compose with Helm charts
- **Advanced Monitoring**: Add observability sidecars
- **Federated Auth**: Additional OIDC providers
- **Lab Analytics**: Separate analytics service consuming audit events
