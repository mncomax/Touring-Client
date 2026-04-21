#!/bin/bash
set -e

# ==============================================
# Touring Client — Nightly Backup Script
# ==============================================
# Erstellt Git-Bundle + Postgres-Dump
# Läuft täglich via LaunchAgent (macOS)

# ==============================================
# Configuration
# ==============================================
BACKUP_DIR=~/Backups/touring-client
DATE=$(date +%F)
REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

# Colors
BLUE='\033[1;34m'
GREEN='\033[1;32m'
YELLOW='\033[1;33m'
RED='\033[1;31m'
RESET='\033[0m'

# ==============================================
# Functions
# ==============================================
log_info() {
    echo -e "${BLUE}[INFO]${RESET} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${RESET} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${RESET} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${RESET} $1"
}

# ==============================================
# Pre-flight Checks
# ==============================================
log_info "Starting backup process for $DATE..."

# Check if backup directory exists, create if not
if [ ! -d "$BACKUP_DIR" ]; then
    log_info "Creating backup directory: $BACKUP_DIR"
    mkdir -p "$BACKUP_DIR"
fi

# Check if we're in a git repository
cd "$REPO_DIR"
if [ ! -d ".git" ]; then
    log_error "Not in a git repository. Aborting."
    exit 1
fi

# ==============================================
# Git Bundle Backup
# ==============================================
log_info "Creating git bundle..."

BUNDLE_FILE="$BACKUP_DIR/$DATE.bundle"

if git bundle create "$BUNDLE_FILE" --all; then
    BUNDLE_SIZE=$(du -h "$BUNDLE_FILE" | cut -f1)
    log_success "Git bundle created: $BUNDLE_FILE ($BUNDLE_SIZE)"
else
    log_error "Failed to create git bundle"
    exit 1
fi

# ==============================================
# Postgres Dump (Supabase)
# ==============================================
log_info "Creating Postgres dump..."

# Load environment variables
if [ -f "$REPO_DIR/.env" ]; then
    source "$REPO_DIR/.env"
else
    log_warning ".env file not found, skipping database backup"
    SKIP_DB=true
fi

if [ -z "$SKIP_DB" ]; then
    if [ -z "$SUPABASE_DB_URL" ]; then
        log_warning "SUPABASE_DB_URL not set, skipping database backup"
    else
        DUMP_FILE="$BACKUP_DIR/$DATE.sql.gz"
        
        # Check if pg_dump is available
        if ! command -v pg_dump &> /dev/null; then
            log_warning "pg_dump not found, skipping database backup"
            log_info "Install PostgreSQL client: brew install postgresql"
        else
            if pg_dump "$SUPABASE_DB_URL" 2>/dev/null | gzip > "$DUMP_FILE"; then
                DUMP_SIZE=$(du -h "$DUMP_FILE" | cut -f1)
                log_success "Postgres dump created: $DUMP_FILE ($DUMP_SIZE)"
            else
                log_error "Failed to create Postgres dump (check credentials)"
                # Don't exit, continue with cleanup
            fi
        fi
    fi
fi

# ==============================================
# Optional: USB Backup (Secrets)
# ==============================================
USB_VOLUME="/Volumes/TouringBackup"

if [ -d "$USB_VOLUME" ]; then
    log_info "USB drive detected, backing up secrets..."
    
    # Copy .env to USB (dated backup)
    if [ -f "$REPO_DIR/.env" ]; then
        cp "$REPO_DIR/.env" "$USB_VOLUME/.env.backup-$DATE"
        log_success "Secrets backed up to USB"
    fi
else
    log_info "USB drive not mounted, skipping secrets backup"
fi

# ==============================================
# Cleanup Old Backups
# ==============================================
log_info "Cleaning old backups (>30 days)..."

# Remove git bundles older than 30 days
DELETED_BUNDLES=$(find "$BACKUP_DIR" -name "*.bundle" -mtime +30 -delete -print | wc -l)
if [ "$DELETED_BUNDLES" -gt 0 ]; then
    log_success "Deleted $DELETED_BUNDLES old git bundle(s)"
fi

# Remove postgres dumps older than 30 days
DELETED_DUMPS=$(find "$BACKUP_DIR" -name "*.sql.gz" -mtime +30 -delete -print | wc -l)
if [ "$DELETED_DUMPS" -gt 0 ]; then
    log_success "Deleted $DELETED_DUMPS old postgres dump(s)"
fi

# ==============================================
# Summary
# ==============================================
echo ""
log_success "Backup completed successfully!"
echo ""
echo "Backup location: $BACKUP_DIR"
echo "Git bundle:      $BUNDLE_FILE"
if [ -f "$DUMP_FILE" ]; then
    echo "Postgres dump:   $DUMP_FILE"
fi
echo ""

# Show disk usage of backup directory
TOTAL_SIZE=$(du -sh "$BACKUP_DIR" | cut -f1)
echo "Total backup size: $TOTAL_SIZE"

# Count files
BUNDLE_COUNT=$(find "$BACKUP_DIR" -name "*.bundle" | wc -l)
DUMP_COUNT=$(find "$BACKUP_DIR" -name "*.sql.gz" | wc -l)
echo "Git bundles:       $BUNDLE_COUNT"
echo "Postgres dumps:    $DUMP_COUNT"
echo ""

exit 0
