# JetBrains OpenAI Proxy

OpenAI-compatible API proxy server for JetBrains AI Assistant. Runs locally and forwards requests to your hosted API provider with automatic authentication.

## Features

- ✅ Streaming support for real-time AI responses
- ✅ Automatic API key injection
- ✅ CORS enabled
- ✅ Comprehensive error handling
- ✅ Request logging for debugging

## Quick Start

### Prerequisites

Install [uv](https://docs.astral.sh/uv/):

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

### Setup

```bash
# Clone or navigate to the project
cd jetbrains-openai-proxy

# Copy the example environment file
cp .env.example .env

# Edit .env with your actual API key
# TARGET_API_URL=https://api.synthetic.new/openai/v1
# API_KEY=your-actual-api-key
# LOCAL_PORT=8000
```

### Run

```bash
# Option 1: Using the run script (recommended)
./run.sh

# Option 2: Direct execution with uv
uv run proxy.py

# Option 3: With environment variables inline
TARGET_API_URL=https://api.synthetic.new/openai/v1 API_KEY=your-key uv run proxy.py
```

## JetBrains Configuration

1. Open **Settings** → **Tools** → **AI Assistant** → **Models**
2. Select **OpenAI API** as provider
3. Set URL to: `http://localhost:8000`
4. Click **Test Connection** (should succeed)
5. Start using AI Assistant!

## Endpoints

- `GET /` - Health check
- `ALL /<path>` - Proxy endpoint (forwards to target API)

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `TARGET_API_URL` | `https://api.synthetic.new/openai/v1` | Target API endpoint |
| `API_KEY` | `your-api-key-here` | Your API authentication key |
| `LOCAL_PORT` | `8000` | Local proxy server port |

## Development

```bash
# Install dependencies explicitly
uv pip install -r requirements.txt

# Run with debug logging
uv run proxy.py
```

## Troubleshooting

**Connection refused:**
- Ensure proxy is running (`./run.sh`)
- Check port is not in use: `lsof -i :8000`

**Authentication errors:**
- Verify `API_KEY` in `.env`
- Check target API is accessible

**Streaming not working:**
- Ensure using latest version of proxy.py
- Check JetBrains IDE is up to date
