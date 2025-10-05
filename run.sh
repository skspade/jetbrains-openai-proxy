#!/bin/bash
# Run the OpenAI proxy using uv

# Load environment variables from .env if it exists
if [ -f .env ]; then
    export $(cat .env | grep -v '^#' | xargs)
fi

# Run the proxy with uv
uv run proxy.py
