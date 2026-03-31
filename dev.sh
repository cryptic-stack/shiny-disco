#!/bin/bash
################################################################################
# Cyber Range Portal - All-in-One Development Setup Script
# 
# Usage:
#   ./dev.sh start      - Start the entire stack
#   ./dev.sh stop       - Stop all containers
#   ./dev.sh reset      - Stop, remove volumes, and start fresh
#   ./dev.sh logs       - Follow all logs
#   ./dev.sh shell api  - Open shell in API container
#   ./dev.sh status     - Check container and service health
#   ./dev.sh help       - Show this help message
#
################################################################################

set -euo pipefail

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_NAME="cyber-range-portal"
COMPOSE_FILE="${SCRIPT_DIR}/docker-compose.yml"
ENV_FILE="${SCRIPT_DIR}/.env"
ENV_EXAMPLE="${SCRIPT_DIR}/.env.example"

################################################################################
# Utility Functions
################################################################################

log_info() {
    echo -e "${BLUE}ℹ${NC} $*"
}

log_success() {
    echo -e "${GREEN}✓${NC} $*"
}

log_warning() {
    echo -e "${YELLOW}⚠${NC} $*"
}

log_error() {
    echo -e "${RED}✗${NC} $*"
}

print_header() {
    echo ""
    echo -e "${BLUE}╔════════════════════════════════════════════════════════════╗${NC}"
    echo -e "${BLUE}║${NC} $1"
    echo -e "${BLUE}╚════════════════════════════════════════════════════════════╝${NC}"
    echo ""
}

check_prerequisites() {
    print_header "Checking Prerequisites"
    
    local missing_tools=()
    
    if ! command -v docker &> /dev/null; then
        missing_tools+=("docker")
    else
        log_success "Docker $(docker --version | grep -oP 'Docker version \K[^,]*')"
    fi
    
    if ! command -v docker-compose &> /dev/null; then
        missing_tools+=("docker-compose")
    else
        log_success "docker-compose $(docker-compose --version | grep -oP '\d+\.\d+\.\d+')"
    fi
    
    if [ ${#missing_tools[@]} -gt 0 ]; then
        log_error "Missing required tools: ${missing_tools[*]}"
        echo ""
        echo "Install Docker & Docker Compose:"
        echo "  macOS:   brew install docker docker-compose"
        echo "  Ubuntu:  sudo apt-get install docker.io docker-compose"
        echo "  Windows: https://www.docker.com/products/docker-desktop"
        exit 1
    fi
    
    log_success "All prerequisites installed"
}

check_env_file() {
    print_header "Checking Environment Configuration"
    
    if [ ! -f "$ENV_FILE" ]; then
        log_warning ".env file not found, creating from template..."
        cp "$ENV_EXAMPLE" "$ENV_FILE"
        log_success "Created .env file (update with your configuration)"
        return 1
    fi
    log_success ".env file exists"
    return 0
}

start_stack() {
    print_header "Starting Cyber Range Portal Stack"
    
    log_info "Building images..."
    docker-compose -f "$COMPOSE_FILE" build --pull
    
    log_info "Starting services..."
    docker-compose -f "$COMPOSE_FILE" up -d
    
    log_success "Stack services started"
    
    wait_for_health
}

stop_stack() {
    print_header "Stopping Cyber Range Portal Stack"
    
    log_info "Stopping containers..."
    docker-compose -f "$COMPOSE_FILE" down
    
    log_success "Stack stopped"
}

reset_stack() {
    print_header "Resetting Cyber Range Portal Stack (⚠️  ALL DATA WILL BE DELETED)"
    
    read -p "Are you absolutely sure? Type 'yes' to continue: " -r
    echo
    if [[ ! $REPLY =~ ^yes$ ]]; then
        log_warning "Reset cancelled"
        return 1
    fi
    
    log_info "Stopping containers..."
    docker-compose -f "$COMPOSE_FILE" down -v
    
    log_success "All data removed"
    
    log_info "Restarting stack..."
    start_stack
}

wait_for_health() {
    print_header "Waiting for Services to be Healthy"
    
    local max_attempts=30
    local attempt=0
    
    while [ $attempt -lt $max_attempts ]; do
        local postgres_healthy=$(docker-compose -f "$COMPOSE_FILE" exec -T postgres pg_isready -U cyber_range &>/dev/null && echo "yes" || echo "no")
        local redis_healthy=$(docker-compose -f "$COMPOSE_FILE" exec -T redis redis-cli ping &>/dev/null && echo "yes" || echo "no")
        
        if [ "$postgres_healthy" = "yes" ] && [ "$redis_healthy" = "yes" ]; then
            log_success "PostgreSQL is healthy"
            log_success "Redis is healthy"
            return 0
        fi
        
        attempt=$((attempt + 1))
        echo -ne "\rWaiting for services... ($attempt/$max_attempts)"
        sleep 1
    done
    
    echo ""
    log_error "Services failed to become healthy"
    return 1
}

init_database() {
    print_header "Initializing Database"
    
    log_info "Running migrations..."
    docker-compose -f "$COMPOSE_FILE" exec -T api bash -c "cd /app && alembic upgrade head" || {
        log_error "Migration failed"
        return 1
    }
    
    log_success "Database migrations completed"
}

seed_data() {
    print_header "Seeding Sample Data"
    
    log_info "Running seed script..."
    docker-compose -f "$COMPOSE_FILE" exec -T api bash -c "cd /app && python -m src.cli.seed_data" || {
        log_error "Seed script failed"
        return 1
    }
    
    log_success "Sample data seeded"
}

show_status() {
    print_header "Service Status"
    
    docker-compose -f "$COMPOSE_FILE" ps
    
    echo ""
    print_header "Health Checks"
    
    log_info "PostgreSQL:"
    docker-compose -f "$COMPOSE_FILE" exec -T postgres pg_isready -U cyber_range && log_success "Healthy" || log_error "Unhealthy"
    
    log_info "Redis:"
    docker-compose -f "$COMPOSE_FILE" exec -T redis redis-cli ping && log_success "Healthy" || log_error "Unhealthy"
    
    log_info "API:"
    curl -s http://localhost:8000/health > /dev/null && log_success "Healthy" || log_error "Unhealthy"
}

show_urls() {
    print_header "Service URLs"
    
    echo -e "${BLUE}Web UI:${NC}       http://localhost:3000"
    echo -e "${BLUE}API:${NC}          http://localhost:8000"
    echo -e "${BLUE}API Docs:${NC}     http://localhost:8000/docs"
    echo -e "${BLUE}API ReDoc:${NC}    http://localhost:8000/redoc"
    echo -e "${BLUE}Database:${NC}     postgres://cyber_range:changeme@localhost:5432/cyber_range"
    echo -e "${BLUE}Redis:${NC}        redis://localhost:6379/0"
    echo ""
}

open_shell() {
    local service=${1:-api}
    print_header "Opening shell in $service"
    docker-compose -f "$COMPOSE_FILE" exec "$service" /bin/bash
}

follow_logs() {
    print_header "Following Logs (Ctrl+C to exit)"
    docker-compose -f "$COMPOSE_FILE" logs -f
}

full_setup() {
    check_prerequisites
    check_env_file || true
    start_stack
    init_database
    seed_data
    show_status
    show_urls
    
    print_header "🎉 Cyber Range Portal is Ready!"
    echo ""
    log_success "All services are running"
    echo ""
    log_info "Next steps:"
    echo "  1. Open http://localhost:3000 in your browser"
    echo "  2. Log in with seeded credentials (see documentation)"
    echo "  3. View scenarios and launch labs"
    echo ""
    log_info "For logs:     ./dev.sh logs"
    log_info "For status:   ./dev.sh status"
    log_info "For help:     ./dev.sh help"
    echo ""
}

show_help() {
    cat << EOF
${BLUE}Cyber Range Portal - Development Tool${NC}

${BLUE}USAGE:${NC}
    ./dev.sh [COMMAND]

${BLUE}COMMANDS:${NC}
    ${YELLOW}start${NC}       Start the entire stack (build + up + init DB)
    ${YELLOW}stop${NC}        Stop all containers (data preserved)
    ${YELLOW}reset${NC}       Stop, remove volumes, and start fresh (⚠️  destructive)
    ${YELLOW}init${NC}        Initialize database and seed sample data
    ${YELLOW}logs${NC}        Follow logs from all services (Ctrl+C to exit)
    ${YELLOW}status${NC}      Show container status and health checks
    ${YELLOW}shell${NC}       Open bash shell in api container
                  Usage: ./dev.sh shell [service]
    ${YELLOW}build${NC}       Rebuild Docker images (without starting)
    ${YELLOW}urls${NC}        Show service URLs
    ${YELLOW}help${NC}        Show this help message

${BLUE}EXAMPLES:${NC}
    ./dev.sh start                     # Complete setup and start
    ./dev.sh logs                      # Watch logs
    ./dev.sh shell api                 # SSH into API container
    ./dev.sh shell postgres            # SSH into database container
    ./dev.sh reset                     # Fresh start (delete all data)

${BLUE}SERVICE NAMES:${NC}
    - api              (FastAPI backend)
    - web              (Next.js frontend)
    - worker           (Async background jobs)
    - postgres         (PostgreSQL database)
    - redis            (Cache and queue)
    - reverse-proxy    (Caddy reverse proxy)

${BLUE}ENVIRONMENT:${NC}
    Settings loaded from: ${ENV_FILE}
    Example settings:     ${ENV_EXAMPLE}

${BLUE}DOCUMENTATION:${NC}
    README:          ${SCRIPT_DIR}/README.md
    Quick Start:     ${SCRIPT_DIR}/QUICKSTART.md
    Start Here:      ${SCRIPT_DIR}/START_HERE.md
    Architecture:    ${SCRIPT_DIR}/docs/architecture/DESIGN.md

EOF
}

################################################################################
# Main Command Handler
################################################################################

main() {
    local command=${1:-start}
    
    case "$command" in
        start)
            full_setup
            ;;
        stop)
            stop_stack
            ;;
        reset)
            reset_stack
            ;;
        init)
            init_database
            seed_data
            ;;
        logs)
            follow_logs
            ;;
        status)
            show_status
            ;;
        urls)
            show_urls
            ;;
        shell)
            open_shell "${2:-api}"
            ;;
        build)
            print_header "Building Docker Images"
            docker-compose -f "$COMPOSE_FILE" build --pull
            ;;
        help|--help|-h)
            show_help
            ;;
        *)
            log_error "Unknown command: $command"
            echo ""
            show_help
            exit 1
            ;;
    esac
}

main "$@"
