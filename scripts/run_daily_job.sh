#!/usr/bin/env bash
# Automated Local Daily 3-Reels Producer & Instagram Dispatcher (No Manual GitHub Clicks Required)
set -e

export PATH="/home/pratik/.local/bin:/home/pratik/.gemini/antigravity-ide/bin:/usr/local/bin:/usr/bin:/bin:$PATH"
[ -f /home/pratik/.bashrc ] && source /home/pratik/.bashrc 2>/dev/null || true

PROJECT_DIR="/home/pratik/stickman-video-director"
cd "$PROJECT_DIR"
[ -f "$PROJECT_DIR/.env" ] && source "$PROJECT_DIR/.env"

MODE="${1:-dispatch}"

echo "=========================================================="
echo "⏰ Local Autopilot ($MODE) at $(date)"
echo "=========================================================="

# Sync cleanly with origin before touching queue/archive
git pull --rebase --autostash origin main || true

if [ "$MODE" = "--produce" ]; then
  # Always keep projects/queue/ stocked with 3 clean Dual-Engine lyric reels
  python3 scripts/dual_engine_lyric_generator.py --top-up 3
  git add projects/queue/ projects/series-dhh-lyric-videos/ 2>/dev/null || true
else
  # Dispatch next reel for current IST slot (12:30-14:15 | 18:30-20:00 | 21:15-23:00)
  python3 scripts/daily_dispatcher.py
  git add projects/queue/ projects/archive/ projects/duplicate_registry.json projects/daily_dispatcher.log projects/auth_status.json 2>/dev/null || true
fi

if ! git diff --cached --quiet; then
  git commit -m "chore: auto-sync local 3/day reel pipeline [skip ci]" || true
  git pull --rebase --autostash origin main || true
  git push origin main || true
fi

echo "🏁 Completed ($MODE) at $(date)"
