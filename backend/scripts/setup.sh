#!/usr/bin/env bash
# Local backend setup. Handles the macOS Command Line Tools libc++ quirk that
# breaks the pyswisseph source build ('cstring' file not found).
set -euo pipefail
cd "$(dirname "$0")/.."

if [[ "$(uname)" == "Darwin" ]]; then
  SDK="$(xcrun --show-sdk-path)"
  export CPLUS_INCLUDE_PATH="${SDK}/usr/include/c++/v1${CPLUS_INCLUDE_PATH:+:$CPLUS_INCLUDE_PATH}"
  echo "macOS: CPLUS_INCLUDE_PATH set to ${SDK}/usr/include/c++/v1"
fi

if [[ ! -d ".venv" ]]; then
  python3 -m venv .venv
fi
# shellcheck disable=SC1091
source .venv/bin/activate
pip install --upgrade pip >/dev/null
pip install -r requirements.txt
echo "Running tests..."
python -m pytest
echo "Done. Start with: source backend/.venv/bin/activate && uvicorn app.main:app --reload"
