.PHONY: help up down logs restart ps backup restore osrm-download osrm-update test lint typecheck format clean

# ==============================================
# Touring Client — Makefile
# ==============================================

# Default target
.DEFAULT_GOAL := help

# Colors for pretty output
BLUE := \033[1;34m
GREEN := \033[1;32m
YELLOW := \033[1;33m
RESET := \033[0m

# ==============================================
# Help
# ==============================================
help: ## Show this help message
	@echo "$(BLUE)Touring Client — Available Commands$(RESET)"
	@echo ""
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "  $(GREEN)%-20s$(RESET) %s\n", $$1, $$2}'
	@echo ""

# ==============================================
# Docker Compose Commands
# ==============================================
up: ## Start all services (docker-compose up -d)
	@echo "$(BLUE)Starting all services...$(RESET)"
	docker-compose up -d
	@echo "$(GREEN)✓ Services started$(RESET)"
	@echo ""
	@echo "Frontend:  http://localhost:3000"
	@echo "API:       http://localhost:8000"
	@echo "API Docs:  http://localhost:8000/docs"
	@echo "OSRM:      http://localhost:5000"

down: ## Stop all services
	@echo "$(BLUE)Stopping all services...$(RESET)"
	docker-compose down
	@echo "$(GREEN)✓ Services stopped$(RESET)"

restart: ## Restart all services
	@echo "$(BLUE)Restarting services...$(RESET)"
	docker-compose restart
	@echo "$(GREEN)✓ Services restarted$(RESET)"

ps: ## Show running containers
	docker-compose ps

logs: ## Show logs (use: make logs SERVICE=api)
	@if [ -z "$(SERVICE)" ]; then \
		docker-compose logs -f; \
	else \
		docker-compose logs -f $(SERVICE); \
	fi

# ==============================================
# Development Commands
# ==============================================
install: ## Install all dependencies (pnpm + uv)
	@echo "$(BLUE)Installing dependencies...$(RESET)"
	pnpm install
	cd apps/api && uv sync
	@echo "$(GREEN)✓ Dependencies installed$(RESET)"

dev: ## Start dev servers (without Docker)
	@echo "$(BLUE)Starting dev servers...$(RESET)"
	turbo run dev

build: ## Build all apps
	@echo "$(BLUE)Building all apps...$(RESET)"
	turbo run build
	@echo "$(GREEN)✓ Build complete$(RESET)"

test: ## Run all tests
	@echo "$(BLUE)Running tests...$(RESET)"
	turbo run test

lint: ## Run all linters
	@echo "$(BLUE)Running linters...$(RESET)"
	turbo run lint
	cd apps/api && uv run ruff check .

typecheck: ## Run type checks
	@echo "$(BLUE)Type checking...$(RESET)"
	turbo run typecheck

format: ## Format all code (Prettier + Ruff)
	@echo "$(BLUE)Formatting code...$(RESET)"
	pnpm prettier --write "**/*.{ts,tsx,js,jsx,json,md}"
	cd apps/api && uv run ruff format .
	@echo "$(GREEN)✓ Code formatted$(RESET)"

clean: ## Clean build artifacts and caches
	@echo "$(BLUE)Cleaning build artifacts...$(RESET)"
	rm -rf node_modules apps/web/.next apps/web/out apps/api/.pytest_cache apps/api/__pycache__
	rm -rf .turbo
	@echo "$(GREEN)✓ Cleaned$(RESET)"

# ==============================================
# Database Commands
# ==============================================
db-push: ## Push Supabase migrations
	@echo "$(BLUE)Pushing database migrations...$(RESET)"
	supabase db push
	@echo "$(GREEN)✓ Migrations applied$(RESET)"

db-reset: ## Reset database (DESTRUCTIVE!)
	@echo "$(YELLOW)⚠️  WARNING: This will delete all data!$(RESET)"
	@read -p "Are you sure? [y/N] " -n 1 -r; \
	echo; \
	if [[ $$REPLY =~ ^[Yy]$$ ]]; then \
		supabase db reset; \
		echo "$(GREEN)✓ Database reset$(RESET)"; \
	else \
		echo "Cancelled."; \
	fi

# ==============================================
# Backup Commands
# ==============================================
backup: ## Create git bundle + DB backup
	@echo "$(BLUE)Creating backups...$(RESET)"
	./scripts/backup.sh
	@echo "$(GREEN)✓ Backup completed$(RESET)"

restore: ## Restore from backup (use: make restore DATE=2026-04-21)
	@if [ -z "$(DATE)" ]; then \
		echo "$(YELLOW)Usage: make restore DATE=2026-04-21$(RESET)"; \
		exit 1; \
	fi
	@echo "$(BLUE)Restoring from backup $(DATE)...$(RESET)"
	./scripts/restore.sh $(DATE)
	@echo "$(GREEN)✓ Restore completed$(RESET)"

# ==============================================
# OSRM Commands
# ==============================================
osrm-download: ## Download OSRM DACH data (initial setup)
	@echo "$(BLUE)Downloading OSRM data (~1.5 GB)...$(RESET)"
	./scripts/osrm-setup.sh
	@echo "$(GREEN)✓ OSRM data ready$(RESET)"

osrm-update: ## Update OSRM data (quarterly)
	@echo "$(BLUE)Updating OSRM data...$(RESET)"
	./scripts/osrm-update.sh
	@echo "$(GREEN)✓ OSRM data updated$(RESET)"

# ==============================================
# Security Commands
# ==============================================
security-scan: ## Run security scans (gitleaks + npm audit + safety)
	@echo "$(BLUE)Running security scans...$(RESET)"
	@echo "Checking for leaked secrets..."
	gitleaks detect --verbose --redact
	@echo ""
	@echo "Checking npm dependencies..."
	cd apps/web && npm audit --audit-level=high
	@echo ""
	@echo "Checking Python dependencies..."
	cd apps/api && uv run safety check
	@echo "$(GREEN)✓ Security scan complete$(RESET)"

# ==============================================
# Deployment Commands (Wave 5)
# ==============================================
deploy-staging: ## Deploy to Hetzner staging
	@echo "$(BLUE)Deploying to staging...$(RESET)"
	./scripts/deploy.sh staging
	@echo "$(GREEN)✓ Deployed to staging$(RESET)"

deploy-prod: ## Deploy to Hetzner production (requires confirmation)
	@echo "$(YELLOW)⚠️  Deploying to PRODUCTION$(RESET)"
	@read -p "Are you sure? [y/N] " -n 1 -r; \
	echo; \
	if [[ $$REPLY =~ ^[Yy]$$ ]]; then \
		./scripts/deploy.sh production; \
		echo "$(GREEN)✓ Deployed to production$(RESET)"; \
	else \
		echo "Cancelled."; \
	fi

# ==============================================
# Utility Commands
# ==============================================
generate-types: ## Generate TypeScript types from OpenAPI
	@echo "$(BLUE)Generating types from OpenAPI spec...$(RESET)"
	cd packages/shared-types && pnpm run generate
	@echo "$(GREEN)✓ Types generated$(RESET)"

check-env: ## Check if all required env vars are set
	@echo "$(BLUE)Checking environment variables...$(RESET)"
	@if [ ! -f .env ]; then \
		echo "$(YELLOW)⚠️  .env file not found. Copy from .env.example:$(RESET)"; \
		echo "  cp .env.example .env"; \
		exit 1; \
	fi
	@echo "$(GREEN)✓ .env file exists$(RESET)"
	@echo "Checking required variables..."
	@grep -E "^[A-Z_]+=" .env.example | cut -d= -f1 | while read var; do \
		if ! grep -q "^$$var=" .env; then \
			echo "$(YELLOW)  Missing: $$var$(RESET)"; \
		fi; \
	done
	@echo "$(GREEN)✓ Environment check complete$(RESET)"

version: ## Show current version
	@echo "$(BLUE)Touring Client$(RESET)"
	@echo "Version: 0.1.0 (Wave 0 - Documentation & Setup)"
