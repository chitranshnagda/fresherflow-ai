#!/usr/bin/env bash
set -euo pipefail
root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
export FRESHERFLOW_DEMO=1
export DEMO_SECRET=${DEMO_SECRET:-$(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')}
export BACKEND_URL=http://127.0.0.1:8100
# Use a demo-only database regardless of any production settings in the shell.
export DATABASE_URL="sqlite:///${root}/backend/fresherflow-preview.sqlite"
unset NEXT_PUBLIC_SUPABASE_URL NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY SUPABASE_URL AI_PROVIDER AI_API_KEY AI_MODEL
cd "$root/backend"
.venv/bin/alembic upgrade head
.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8100 &
backend_pid=$!
trap 'kill "$backend_pid" 2>/dev/null || true' EXIT
cd "$root/frontend"
npm run build
kill -0 "$backend_pid"
npm start -- --hostname "${FRESHERFLOW_PREVIEW_HOST:-127.0.0.1}"
