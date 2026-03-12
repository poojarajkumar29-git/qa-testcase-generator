#!/usr/bin/env bash
set -e

echo ""
echo "=== QA Testcase Generator - Setup ==="
echo ""

# Check Python 3 is available
if ! command -v python3 &>/dev/null; then
    echo "ERROR: python3 is not installed. Please install Python 3.9 or later."
    exit 1
fi

PYTHON_VERSION=$(python3 -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')")
echo "Found Python $PYTHON_VERSION"

# Create virtual environment if it doesn't exist
if [ ! -d ".venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv .venv
else
    echo "Virtual environment already exists, skipping creation."
fi

# Activate virtual environment
source .venv/bin/activate

# Install dependencies
echo "Installing dependencies..."
pip install --quiet --upgrade pip
pip install --quiet -r requirements.txt
echo "Dependencies installed."

# Create .env from .env.example if .env doesn't exist
if [ ! -f ".env" ]; then
    cp .env.example .env
    echo ""
    echo "Created .env from .env.example."
    echo ""
    echo "ACTION REQUIRED: Open .env and fill in your credentials:"
    echo "  - ATLASSIAN_BASE_URL"
    echo "  - ATLASSIAN_EMAIL"
    echo "  - ATLASSIAN_API_TOKEN  (get from: https://id.atlassian.com/manage-profile/security/api-tokens)"
    echo "  - LLM_API_KEY          (get from: https://platform.openai.com/api-keys)"
    echo ""
else
    echo ".env already exists, skipping."
fi

# Create output directory
mkdir -p output

echo ""
echo "=== Setup complete! ==="
echo ""
echo "To generate test cases, run:"
echo "  source .venv/bin/activate"
echo "  python3 main.py --jira <JIRA-ID>"
echo ""
echo "Example:"
echo "  python3 main.py --jira ES-77127"
echo ""
