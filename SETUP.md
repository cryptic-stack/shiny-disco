# 🚀 Quick Start - 5 Minutes

## One-Command Setup (Recommended)

```bash
# Clone the repo
git clone https://github.com/cryptic-stack/shiny-disco.git
cd shiny-disco

# Run the all-in-one setup script
./dev.sh start
```

That's it! The script will:
1. ✅ Check prerequisites (Docker, Docker Compose)
2. ✅ Validate environment configuration
3. ✅ Build images
4. ✅ Start all 6 services
5. ✅ Wait for services to be healthy
6. ✅ Initialize the PostgreSQL database
7. ✅ Seed sample data
8. ✅ Show you the URLs to access

## Alternative: Using Make

```bash
make start
```

## Access the Portal

Once started, open your browser:

| Service | URL |
|---------|-----|
| **Web UI** | http://localhost:3000 |
| **API** | http://localhost:8000 |
| **API Docs** | http://localhost:8000/docs |
| **API ReDoc** | http://localhost:8000/redoc |

## Common Commands

```bash
# Follow logs (Ctrl+C to exit)
./dev.sh logs

# Check service health
./dev.sh status

# Open shell in API container
./dev.sh shell api

# See all available commands
./dev.sh help

# Stop all containers (data preserved)
./dev.sh stop

# Factory reset (delete all data)
./dev.sh reset
```

## Make Targets

```bash
make help          # Show all available commands
make start         # Start the stack
make stop          # Stop the stack
make logs          # Follow logs
make status        # Check health
make reset         # Factory reset
make shell         # Open API shell
make test          # Run tests
make lint          # Check code quality
```

## Troubleshooting

**Port already in use?**
```bash
# Change ports in .env
POSTGRES_PORT=5433
REDIS_PORT=6380
# etc.
```

**Docker not available?**
Install Docker Desktop: https://www.docker.com/products/docker-desktop

**Permission denied on .sh files?**
```bash
chmod +x dev.sh scripts/*.sh
```

**Docker Compose version issue?**
```bash
# Install latest version
pip install --upgrade docker-compose
```

## What's Running?

- **PostgreSQL 15** - Database (port 5432)
- **Redis 7** - Cache & job queue (port 6379)  
- **FastAPI** - Backend API (port 8000)
- **Next.js** - Frontend (port 3000)
- **Caddy** - Reverse proxy (ports 80, 443)
- **Worker** - Background jobs (container)

## Next Steps

1. Read [START_HERE.md](START_HERE.md) for platform overview
2. Check [docs/architecture/DESIGN.md](docs/architecture/DESIGN.md) for system design
3. View [docs/api/ENDPOINTS.md](docs/api/ENDPOINTS.md) for API reference

## Project Structure

```
cyber-range-portal/
├── apps/
│   ├── api/       ← FastAPI backend
│   ├── web/       ← Next.js frontend
│   └── worker/    ← Background jobs
├── scenarios/     ← Lab definitions
├── packages/      ← Shared modules
├── infra/         ← Infrastructure configs
├── docs/          ← Documentation
└── dev.sh         ← All-in-one setup script
```

## More Help

```bash
./dev.sh help      # Full command documentation
make help          # Make targets
```

Enjoy! 🎉
