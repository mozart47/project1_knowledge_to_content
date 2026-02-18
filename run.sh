#!/usr/bin/env bash
set -e

# Kindle Highlights → Instagram — local dev runner

# 1. Create virtual env if it doesn't exist
if [ ! -d ".venv" ]; then
  echo "Creating virtual environment…"
  python3 -m venv .venv
fi

# 2. Activate
source .venv/bin/activate

# 3. Install dependencies (quiet if already up to date)
pip install -q -r requirements.txt

# 4. Check for .env
if [ ! -f ".env" ]; then
  echo ""
  echo "⚠️  No .env file found."
  echo "   Copy .env.example to .env and add your ANTHROPIC_API_KEY."
  echo "   The app will start, but content generation will fail without it."
  echo ""
fi

# 5. Start server
echo "Starting server at http://localhost:8000"
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
