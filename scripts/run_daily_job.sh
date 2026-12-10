#!/usr/bin/env bash
# Automated Local Daily 1 High-Impact Reel/Day Pipeline (20:30 IST Alternating 2D Sunset <-> 3D)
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

git pull --rebase --autostash origin main || true

if [ "$MODE" = "--produce" ]; then
  python3 scripts/stage_user_reel.py --scan
  python3 scripts/dual_engine_lyric_generator.py --top-up 3
  find projects/user_uploads/staged -maxdepth 1 -type f -size -95M -exec git add {} + 2>/dev/null || true
  git add projects/queue/ projects/series-dhh-lyric-videos/ 2>/dev/null || true
else
  # Dispatch 1/day Peak Reel (19:30-23:00 IST, alternating 2D Sunset <-> 3D)
  python3 scripts/daily_dispatcher.py
  git add projects/queue/ projects/archive/ projects/duplicate_registry.json projects/daily_dispatcher.log projects/auth_status.json 2>/dev/null || true
fi

if ! git diff --cached --quiet; then
  git commit -m "chore: auto-sync 3/day reel pipeline ($MODE) [skip ci]" || true
  git pull --rebase --autostash origin main || true
  git push origin main || true
fi

echo "🏁 Completed ($MODE) at $(date)"
