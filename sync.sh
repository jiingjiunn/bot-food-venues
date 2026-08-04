#!/bin/bash
# Sync script for food-venues profile
# Usage: ./sync.sh [push|pull]

set -e

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
FOOD_DIR="$HOME/second-brain/lunch"
SKILLS_DIR="$HOME/.hermes/profiles/food-venues/skills"

push_changes() {
    echo "📤 Pushing local changes to repo..."
    
    # Sync food listings
    echo "  → Food listings..."
    rsync -av --delete "$FOOD_DIR/" "$REPO_DIR/" \
        --exclude=".git" \
        --exclude="*.log" \
        --exclude="__pycache__" \
        --exclude=".DS_Store"
    
    # Sync skills (excluding backup files)
    echo "  → Skills..."
    rsync -av --delete "$SKILLS_DIR/" "$REPO_DIR/skills/" \
        --exclude=".curator_backups" \
        --exclude=".curator_state" \
        --exclude=".bundled_manifest" \
        --exclude=".usage.json" \
        --exclude="*.tar.gz" \
        --exclude="__pycache__" \
        --exclude="*.pyc" \
        --exclude=".git"
    
    # Git commit
    cd "$REPO_DIR"
    git add -A
    if git diff --cached --quiet; then
        echo "  → No changes to commit"
    else
        git commit -m "Sync: $(date '+%Y-%m-%d %H:%M')"
        echo "  → Committed changes"
    fi
}

pull_changes() {
    echo "📥 Pulling repo changes to profile..."
    
    # Pull latest from remote
    cd "$REPO_DIR"
    git pull origin main 2>/dev/null || git pull origin master 2>/dev/null || echo "  ⚠️  Could not pull from remote (may be first push)"
    
    # Sync food listings
    echo "  → Food listings..."
    mkdir -p "$FOOD_DIR"
    rsync -av "$REPO_DIR/" "$FOOD_DIR/" \
        --exclude=".git" \
        --exclude="skills" \
        --exclude="README.md" \
        --exclude="sync.sh" \
        --exclude=".gitignore"
    
    # Sync skills
    echo "  → Skills..."
    mkdir -p "$SKILLS_DIR"
    rsync -av "$REPO_DIR/skills/" "$SKILLS_DIR/" \
        --exclude=".curator_backups" \
        --exclude=".curator_state" \
        --exclude=".bundled_manifest" \
        --exclude=".usage.json" \
        --exclude="*.tar.gz" \
        --exclude="__pycache__" \
        --exclude="*.pyc" \
        --exclude=".git"
    
    echo "  ✅ Pull complete"
}

case "${1:-push}" in
    push)
        push_changes
        ;;
    pull)
        pull_changes
        ;;
    *)
        echo "Usage: $0 [push|pull]"
        exit 1
        ;;
esac