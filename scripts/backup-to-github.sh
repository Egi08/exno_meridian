#!/bin/bash
# Auto-backup meridian bot to GitHub
# Runs every 6 hours via cron
# NEVER touches .env, user-config.json, or state files

set -e

cd /root/meridian

# Safety: verify .gitignore protects sensitive files
if ! grep -q '\.env' .gitignore; then
  echo "[BACKUP] ERROR: .gitignore missing .env protection! Aborting."
  exit 1
fi

if ! grep -q 'user-config.json' .gitignore; then
  echo "[BACKUP] ERROR: .gitignore missing user-config.json protection! Aborting."
  exit 1
fi

# Check for changes
CHANGED=$(git status --porcelain | wc -l)
if [ "$CHANGED" -eq 0 ]; then
  echo "[BACKUP] No changes to commit."
  exit 0
fi

# Stage all tracked and new files (but .gitignore protects secrets)
git add -A

# Generate commit message with timestamp and changed files
TIMESTAMP=$(date '+%Y-%m-%d %H:%M:%S WIB')
FILES=$(git diff --cached --name-only | head -5 | tr '\n' ', ' | sed 's/,$//')
if [ "$(git diff --cached --name-only | wc -l)" -gt 5 ]; then
  FILES="${FILES} +$(( $(git diff --cached --name-only | wc -l) - 5 )) more"
fi

git commit -m "auto-backup: ${TIMESTAMP}" -m "Files: ${FILES}" --no-verify 2>/dev/null || {
  echo "[BACKUP] Nothing to commit."
  exit 0
}

# Push to origin
git push origin main 2>&1 || {
  echo "[BACKUP] Push failed! Will retry next cycle."
  exit 1
}

echo "[BACKUP] ✅ Pushed to GitHub: ${FILES}"
