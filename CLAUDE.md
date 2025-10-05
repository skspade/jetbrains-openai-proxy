# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

OpenAI-compatible API proxy server for JetBrains AI Assistant. A single-file Flask application that runs locally and forwards requests to a hosted API provider with automatic authentication.

**Core Architecture:** Simple HTTP proxy pattern - intercepts requests from JetBrains IDE, injects API key authentication, forwards to target API, and streams responses back.

## Key Commands

### Running the Proxy
```bash
# Recommended method (loads .env automatically)
./run.sh

# Direct execution with uv
uv run proxy.py

# With inline environment variables
TARGET_API_URL=https://api.synthetic.new/openai/v1 API_KEY=your-key uv run proxy.py
```

### Setup
```bash
# Install uv package manager first
curl -LsSf https://astral.sh/uv/install.sh | sh

# Create environment configuration
cp .env.example .env
# Then edit .env with actual API_KEY and TARGET_API_URL
```

## Architecture Details

**Single-file application:** `proxy.py` contains the entire proxy server (Flask app with 3 main routes).

**Key routes:**
- `/models` (GET) - Caches model list responses to reduce latency for JetBrains' frequent polling
- `/<path>` (ALL methods) - Main proxy endpoint that forwards all requests with API key injection
- `/health` - Simple health check endpoint

**Streaming handling:** The proxy detects `text/event-stream` content type and uses `stream_with_context()` to properly forward chunked responses for real-time AI interactions (proxy.py:109-133).

**Authentication injection:** All proxied requests have `Authorization: Bearer {API_KEY}` header automatically added (proxy.py:86), allowing JetBrains to connect without API key configuration.

**Caching strategy:** The `/models` endpoint uses an in-memory cache (proxy.py:21) because JetBrains polls this endpoint frequently but the model list rarely changes.

## Configuration

Environment variables (set in `.env` file):
- `TARGET_API_URL` - The OpenAI-compatible API endpoint to proxy to (default: https://api.synthetic.new/openai/v1)
- `API_KEY` - Authentication key for the target API
- `LOCAL_PORT` - Port for the local proxy server (default: 8000)

## JetBrains Integration

Configure in: **Settings → Tools → AI Assistant → Models**
- Provider: OpenAI API
- URL: `http://localhost:8000`
- No API key needed (proxy handles it)

## Dependencies

Managed via `uv` (Astral's package manager):
- `flask>=3.0.0` - Web server framework
- `flask-cors>=4.0.0` - CORS support for browser-based tools
- `requests>=2.31.0` - HTTP client for forwarding requests

Dependencies are declared in `pyproject.toml` and locked in `uv.lock`.
