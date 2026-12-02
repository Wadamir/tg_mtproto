# Define default shell environment
SHELL := /bin/bash

# Configuration and path variables
BOT_CONTAINER_NAME := xray-bot
DB_FILE_PATH := storage/db/bot.sqlite3

.PHONY: help up down restart status logs clean db-reset full-reset update restart-bot

# Display available automation commands by default
help:
	@echo "Available automation commands:"
	@echo "  make up         - Build and start the bot container in background"
	@echo "  make down       - Stop and remove all running containers and networks"
	@echo "  make restart    - Completely restart infrastructure with fresh configurations"
	@echo "  make status     - Show actual status of infrastructure containers"
	@echo "  make logs       - Follow latest Python bot container runtime output streams"
	@echo "  make clean      - Safely remove unused build cache and dangling images to save space"
	@echo "  make db-reset   - Safely clear internal database and force clean rebuild with no-cache flag"
	@echo "  make full-reset - Pull latest changes via git, reset database, and rebuild entire stack with no-cache"
	@echo "  make update        - Pull latest changes via git and recreate containers (keeps database)"
	@echo "  make restart-bot   - Force-recreate only the bot container (re-reads .env)"

# Build image and launch container infrastructure
up:
	docker compose up -d --build

# Bring down running container environments and clear networks
down:
	docker compose down

# Stop application instances, apply variable configurations and start cleanly
restart: down up

# Inspect current runtime status metrics of infrastructure containers
status:
	docker compose ps

# Follow bot container console log output streams live
logs:
	docker compose logs -f bot --tail 50

# Prune unused docker build cache and dangling images to avoid disk exhaustion
clean:
	@echo "Pruning unused build layers and dangling images..."
	docker builder prune -f
	docker image prune -f

# Remove internal database state structures and perform a forced clean image rebuild without cache
db-reset: clean
	@if [ -f $(DB_FILE_PATH) ]; then \
		docker compose down; \
		rm -f $(DB_FILE_PATH); \
		echo "Database file $(DB_FILE_PATH) successfully removed."; \
		docker compose build --no-cache && docker compose up -d; \
	else \
		echo "Database file $(DB_FILE_PATH) does not exist. Executing forced clean re-build..."; \
		docker compose down; \
		docker compose build --no-cache && docker compose up -d; \
	fi
	$(MAKE) clean

# Complete pipeline: fetch production changes, wipe state tables, and re-compile application layers cleanly
full-reset: clean
	@echo "Starting full repository update and environment rebuild workflow..."
	git pull --rebase
	@if [ -f $(DB_FILE_PATH) ]; then \
		docker compose down; \
		rm -f $(DB_FILE_PATH); \
		echo "Database state storage dropped successfully."; \
	else \
		docker compose down; \
	fi
	docker compose build --no-cache || (sleep 10 && docker compose build --no-cache)
	docker compose up -d
	$(MAKE) clean
	@echo "Forced clean pipeline full-reset execution completed successfully."

# Pull latest code and recreate containers without touching the database
update:
	git pull --rebase
	docker compose up -d --build --force-recreate

# Recreate a single container so it re-reads .env
restart-bot:
	docker compose up -d --force-recreate bot
