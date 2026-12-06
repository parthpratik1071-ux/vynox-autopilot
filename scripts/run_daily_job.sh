#!/usr/bin/env bash
# Automated Local Daily 4-Reels Pipeline (3 AI Lyric Reels + 1 User Reel at 18:30 IST EXACT)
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

if [ "$MODE" = "--exact-user" ]; then
  # Fire immediately at 18:30:00 IST SHARP (pre-flight git pull & staging already ran at 18:28 IST)
  python3 scripts/daily_dispatcher.py --fast-exact
  git add projects/queue/ projects/archive/ projects/duplicate_registry.json projects/daily_dispatcher.log projects/auth_status.json 2>/dev/null || true
elif [ "$MODE" = "--prep-user" ]; then
  git pull --rebase --autostash origin main || true
  python3 scripts/stage_user_reel.py --scan
  find projects/user_uploads/staged -maxdepth 1 -type f -size -95M -exec git add {} + 2>/dev/null || true
  git add projects/queue/ 2>/dev/null || true
elif [ "$MODE" = "--produce" ]; then
  git pull --rebase --autostash origin main || true
  python3 scripts/stage_user_reel.py --scan
  python3 scripts/dual_engine_lyric_generator.py --top-up 3
  find projects/user_uploads/staged -maxdepth 1 -type f -size -95M -exec git add {} + 2>/dev/null || true
  git add projects/queue/ projects/series-dhh-lyric-videos/ 2>/dev/null || true
else
  # Dispatch AI Lyric Slots (13:05 | 20:30 | 22:15 IST)
  git pull --rebase --autostash origin main || true
  python3 scripts/daily_dispatcher.py
  git add projects/queue/ projects/archive/ projects/duplicate_registry.json projects/daily_dispatcher.log projects/auth_status.json 2>/dev/null || true
fi

if ! git diff --cached --quiet; then
  git commit -m "chore: auto-sync 4/day reel pipeline ($MODE) [skip ci]" || true
  git pull --rebase --autostash origin main || true
  git push origin main || true
fi

echo "🏁 Completed ($MODE) at $(date)"
