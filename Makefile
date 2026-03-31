.PHONY: help start stop reset logs init status build shell urls dev clean test

# Default target
help:
	@echo "Cyber Range Portal - Makefile Commands"
	@echo ""
	@echo "Quick Start:"
	@echo "  make start          Start the entire stack"
	@echo "  make stop           Stop all containers"
	@echo "  make reset          Factory reset (delete all data)"
	@echo ""
	@echo "Development:"
	@echo "  make dev            Alias for 'make start'"
	@echo "  make logs           Follow logs"
	@echo "  make status         Check service health"
	@echo "  make shell          Open API shell"
	@echo ""
	@echo "Maintenance:"
	@echo "  make clean          Remove containers, networks, volumes"
	@echo "  make build          Rebuild images"
	@echo "  make init           Initialize DB and seed data"
	@echo ""
	@echo "Testing:"
	@echo "  make test           Run test suite"
	@echo ""
	@echo "Documentation:"
	@echo "  make urls           Show service URLs"
	@echo "  make info           Show configuration info"

start:
	@./dev.sh start

stop:
	@./dev.sh stop

reset:
	@./dev.sh reset

logs:
	@./dev.sh logs

init:
	@./dev.sh init

status:
	@./dev.sh status

urls:
	@./dev.sh urls

shell:
	@./dev.sh shell api

build:
	@./dev.sh build

dev: start

clean:
	@echo "Removing containers, networks, and volumes..."
	@docker-compose down -v
	@echo "Done!"

info:
	@echo "Project: Cyber Range Portal"
	@echo "Repo: https://github.com/cryptic-stack/shiny-disco"
	@echo ""
	@docker --version
	@docker-compose --version

test:
	@docker-compose exec -T api pytest tests/ -v

test-watch:
	@docker-compose exec -T api pytest tests/ -v --tb=short -x

lint:
	@docker-compose exec -T api ruff check .
	@docker-compose exec -T api mypy src/

format:
	@docker-compose exec -T api ruff format .

db-migrate:
	@docker-compose exec -T api alembic upgrade head

db-rollback:
	@docker-compose exec -T api alembic downgrade -1

db-shell:
	@docker-compose exec postgres psql -U cyber_range -d cyber_range

redis-shell:
	@docker-compose exec redis redis-cli

api-shell:
	@docker-compose exec api /bin/bash

web-shell:
	@docker-compose exec web /bin/bash

worker-shell:
	@docker-compose exec worker /bin/bash

ps:
	@docker-compose ps

.SILENT: help info
