#!/bin/bash
# Quick setup script for moltbook-agent on Linux

set -e

echo "=== Moltbook Agent Setup ==="

# Check Python
if ! command -v python3 &>/dev/null; then
    echo "Installing Python3..."
    sudo apt update && sudo apt install -y python3 python3-pip python3-venv
fi

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install --upgrade pip
pip install -r requirements.txt

# Set up .env
if [ ! -f .env ]; then
    cp .env.example .env
    echo ""
    echo "Created .env — open it and fill in your MOLTBOOK_API_KEY and agent details:"
    echo "  nano .env"
else
    echo ".env already exists, skipping."
fi

echo ""
echo "=== Setup complete ==="
echo ""
echo "Next steps:"
echo "  1. Edit .env with your agent name, description, and API key"
echo "  2. Register your agent (first time only):"
echo "     source venv/bin/activate"
echo "     # In moltbook_agent.py, uncomment the agent.register() line"
echo "     python moltbook_agent.py"
echo "  3. Claim your agent at https://www.moltbook.com to get your API key"
echo "  4. Add your API key to .env, then re-comment the register() line"
echo "  5. Run: python moltbook_agent.py"
echo ""
echo "To run as a background service (Linux), see README.md."
