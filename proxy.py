#!/usr/bin/env python3
"""
OpenAI-compatible API Proxy Server for JetBrains AI Assistant
Runs locally and forwards requests to a hosted provider with API key injection.
"""
import json
import os
import requests
from flask import Flask, request, Response, stream_with_context
from flask_cors import CORS

# Configuration
TARGET_API_URL = os.getenv("TARGET_API_URL", "https://api.synthetic.new/openai/v1")
API_KEY = os.getenv("API_KEY", "your-api-key-here")
LOCAL_PORT = int(os.getenv("LOCAL_PORT", "8000"))

app = Flask(__name__)
CORS(app)  # Enable CORS for all routes

# In-memory cache for /models endpoint
models_cache = None

@app.route('/models', methods=['GET'])
def get_models():
    """Handle /models endpoint with caching."""
    global models_cache

    # Return cached response if available
    if models_cache is not None:
        print(f"→ GET /models (cached) → {models_cache['status_code']}")
        return Response(models_cache['content'], models_cache['status_code'], models_cache['headers'])

    # Cache miss - forward the request
    target_url = f"{TARGET_API_URL}/models"

    headers = dict(request.headers)
    headers['Authorization'] = f'Bearer {API_KEY}'
    headers.pop('Host', None)
    headers.pop('Content-Length', None)

    print(f"→ GET {target_url} (caching)")

    try:
        resp = requests.get(
            url=target_url,
            headers=headers,
            params=request.args,
            timeout=30
        )

        # Log response status
        print(f"← {resp.status_code} from {target_url}")

        # Log response body for errors
        if resp.status_code >= 400:
            print(f"✗ Error response: {resp.text[:500]}")
        elif resp.status_code >= 200 and resp.status_code < 300:
            # Check if 2xx response contains error in body
            try:
                body = resp.json()
                if 'error' in body:
                    print(f"⚠️  Warning: 2xx response contains error: {json.dumps(body, indent=2)}")
            except:
                pass

        # Prepare response headers
        excluded_headers = ['content-encoding', 'content-length', 'transfer-encoding', 'connection']
        response_headers = [
            (name, value) for name, value in resp.headers.items()
            if name.lower() not in excluded_headers
        ]

        # Cache the response
        models_cache = {
            'content': resp.content,
            'status_code': resp.status_code,
            'headers': response_headers
        }

        return Response(resp.content, resp.status_code, response_headers)

    except requests.exceptions.Timeout:
        print("✗ Request timeout")
        return {"error": "Request to API timed out"}, 504
    except requests.exceptions.ConnectionError:
        print(f"✗ Connection error to {TARGET_API_URL}")
        return {"error": "Could not connect to target API"}, 502
    except Exception as e:
        print(f"✗ Error: {e}")
        return {"error": str(e)}, 500

@app.route('/<path:path>', methods=['GET', 'POST', 'PUT', 'DELETE', 'PATCH', 'OPTIONS'])
def proxy(path):
    """Forward all requests to the target API with API key injected."""

    # Construct the target URL
    target_url = f"{TARGET_API_URL}/{path}"

    # Get the original headers and add/override the Authorization header
    headers = dict(request.headers)
    headers['Authorization'] = f'Bearer {API_KEY}'

    # Remove problematic headers
    headers.pop('Host', None)
    headers.pop('Content-Length', None)  # Let requests recalculate this

    # Log the request with body preview for POST/PUT/PATCH
    request_body = request.get_data()
    if request.method in ['POST', 'PUT', 'PATCH'] and request_body:
        try:
            body_preview = json.loads(request_body)
            # Truncate messages if present
            if 'messages' in body_preview:
                msg_count = len(body_preview['messages'])
                body_preview['messages'] = f"[{msg_count} messages]"
            print(f"→ {request.method} {target_url}")
            print(f"  Request: {json.dumps(body_preview, indent=2)}")
        except:
            print(f"→ {request.method} {target_url}")
            print(f"  Request body: {len(request_body)} bytes")
    else:
        print(f"→ {request.method} {target_url}")

    # Forward the request
    try:
        resp = requests.request(
            method=request.method,
            url=target_url,
            headers=headers,
            data=request_body,
            params=request.args,
            allow_redirects=False,
            stream=True,  # Important for streaming responses
            timeout=120  # 2 minute timeout for long-running requests
        )

        # Check if this is a streaming response
        is_streaming = 'text/event-stream' in resp.headers.get('Content-Type', '')

        if is_streaming:
            print(f"← {resp.status_code} (streaming)")

            # Stream the response chunk by chunk
            chunk_count = [0]  # Use list to allow modification in nested function
            def generate():
                try:
                    for chunk in resp.iter_content(chunk_size=None, decode_unicode=False):
                        if chunk:
                            chunk_count[0] += 1
                            yield chunk
                    print(f"  Streaming complete: {chunk_count[0]} chunks")
                except Exception as e:
                    print(f"✗ Streaming error after {chunk_count[0]} chunks: {e}")
                    error_data = json.dumps({"error": str(e)})
                    yield f"data: {error_data}\n\n".encode()

            # Preserve important headers for streaming
            response_headers = {
                key: value for key, value in resp.headers.items()
                if key.lower() not in ['content-encoding', 'content-length', 'transfer-encoding', 'connection']
            }

            return Response(
                stream_with_context(generate()),
                status=resp.status_code,
                headers=response_headers
            )
        else:
            # For non-streaming responses, return the full content
            print(f"← {resp.status_code} from {target_url}")

            # Log response body for errors or suspicious 2xx responses
            if resp.status_code >= 400:
                print(f"✗ Error response: {resp.text[:500]}")
            elif resp.status_code >= 200 and resp.status_code < 300:
                try:
                    body = resp.json()
                    if 'error' in body:
                        print(f"⚠️  Warning: 2xx response contains error: {json.dumps(body, indent=2)}")
                except:
                    pass

            excluded_headers = ['content-encoding', 'content-length', 'transfer-encoding', 'connection']
            response_headers = [
                (name, value) for name, value in resp.headers.items()
                if name.lower() not in excluded_headers
            ]

            return Response(resp.content, resp.status_code, response_headers)

    except requests.exceptions.Timeout:
        print("✗ Request timeout")
        return {"error": "Request to API timed out"}, 504
    except requests.exceptions.ConnectionError:
        print(f"✗ Connection error to {TARGET_API_URL}")
        return {"error": "Could not connect to target API"}, 502
    except Exception as e:
        print(f"✗ Error: {e}")
        return {"error": str(e)}, 500

@app.route('/health')
def index():
    """Health check endpoint."""
    return {
        "status": "running",
        "target": TARGET_API_URL,
        "message": "OpenAI-compatible proxy is running",
        "endpoints": {
            "health": "/health",
            "proxy": "/<path>"
        }
    }

if __name__ == '__main__':
    # Validate configuration
    if API_KEY == "your-api-key-here":
        print("⚠️  WARNING: Using default API key. Set API_KEY environment variable!")

    print(f"🚀 Starting OpenAI proxy server...")
    print(f"   Local URL:  http://localhost:{LOCAL_PORT}")
    print(f"   Target API: {TARGET_API_URL}")
    print(f"   API Key:    {'*' * 20}{API_KEY[-4:] if len(API_KEY) > 4 else '****'}")
    print(f"\n✓ Forwarding all requests to {TARGET_API_URL} with authentication")
    print(f"✓ Configure JetBrains to use: http://localhost:{LOCAL_PORT}\n")

    app.run(host='0.0.0.0', port=LOCAL_PORT, debug=False)
