# Glasseye AI OS API Server

FastAPI-based REST API server for Glasseye AI Operating System.

## Quick Start

### Installation

```bash
cd /home/x/GlassseyeOS/api
pip install fastapi uvicorn websocket-client psutil pyjwt
```

### Run Server

```bash
python server.py
```

The server will start on `http://localhost:8000`

### Access Documentation

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **OpenAPI Schema**: http://localhost:8000/openapi.json

## Default API Key

On server startup, a default API key is printed to the console. Use this key for authentication:

```
X-API-Key: gls_xxxxxxxxxxxxx
```

## Architecture

```
api/
├── server.py          # Main FastAPI application
├── models.py          # Pydantic data models
├── auth.py            # Authentication & authorization
├── websocket.py       # WebSocket connection manager
└── README.md          # This file
```

## Features

✅ **Complete REST API** with all CRUD operations  
✅ **API Key authentication** with role-based access  
✅ **WebSocket streaming** for real-time updates  
✅ **Auto-generated documentation** via Swagger/ReDoc  
✅ **Rate limiting** per API key  
✅ **CORS support** for web clients  
✅ **Error handling** with consistent responses  

## Endpoints

### Scans
- `POST /api/v1/scans/start` - Start scan
- `GET /api/v1/scans/{id}` - Get scan
- `GET /api/v1/scans/{id}/findings` - Get findings
- `DELETE /api/v1/scans/{id}` - Cancel scan
- `GET /api/v1/scans` - List scans

### Agents
- `POST /api/v1/agents/create` - Create agent
- `GET /api/v1/agents` - List agents
- `POST /api/v1/agents/{id}/execute` - Execute task
- `GET /api/v1/agents/{id}/status` - Agent status

### Findings
- `GET /api/v1/findings` - List findings
- `GET /api/v1/findings/{id}` - Get finding
- `POST /api/v1/findings/{id}/submit` - Submit to HackerOne

### Metrics
- `GET /api/v1/metrics/system` - System metrics
- `GET /api/v1/metrics/revenue` - Revenue report
- `GET /api/v1/metrics/agents` - Agent performance

### Auth
- `POST /api/v1/auth/token` - Get JWT token
- `POST /api/v1/auth/api-key` - Create API key
- `DELETE /api/v1/auth/api-key/{id}` - Revoke key

### WebSocket
- `WS /ws` - Real-time updates

## Development

### Run Tests

```bash
cd /home/x/GlassseyeOS
pytest tests/api/test_api.py -v
```

### Enable Debug Mode

```python
uvicorn.run(
    "server:app",
    host="0.0.0.0",
    port=8000,
    reload=True,
    log_level="debug",
)
```

## Production Deployment

### Using Uvicorn

```bash
uvicorn api.server:app --host 0.0.0.0 --port 8000 --workers 4
```

### Using Docker

```bash
docker build -t glasseye-api .
docker run -p 8000:8000 glasseye-api
```

### Environment Variables

```bash
export GLASSEYE_SECRET_KEY="your-secret-key"
export GLASSEYE_DATABASE_URL="postgresql://..."
export GLASSEYE_REDIS_URL="redis://..."
```

## Security

- Use HTTPS in production
- Rotate API keys regularly
- Enable rate limiting
- Use strong JWT secrets
- Implement request validation
- Enable CORS selectively

## License

MIT
