#!/bin/sh
# Gebruik: sudo pp-deploy <branch>     (zonder argument: main)
# Zet /opt/pixelpeak op een branch om die te testen voor de merge, en daarna terug op main (stap 14).
set -e
B="${1:-main}"
cd /opt/pixelpeak
git fetch --prune
git switch "$B" 2>/dev/null || git switch -c "$B" --track "origin/$B"
git pull --ff-only
echo "Nu op: $(git branch --show-current) @ $(git log --oneline -1)"
