# Chef API

Chef API is a FastAPI backend for storing recipes and users, featuring MongoDB persistence,
JWT authentication, and optional Gemini-powered recipe extraction from YouTube content.

This guide covers deploying the service on an Ubuntu server.

## Prerequisites

- Ubuntu 22.04 LTS (or similar) with sudo access.
- A domain or IP address for accessing the API.
- Installed system packages:
  - `git`
  - `python3.10` and `python3.10-venv`
  - `docker` and `docker-compose` (for MongoDB container)
- A MongoDB instance (local via Docker or remote Cluster).
- Gemini API key (if using automated recipe extraction).

## 1. System Preparation

```bash
sudo apt update && sudo apt upgrade -y
sudo apt install -y git python3.10 python3.10-venv python3-pip docker.io docker-compose
sudo usermod -aG docker $USER
# Log out/in for docker group changes to take effect
```

## 2. Clone the Repository

```bash
mkdir -p ~/apps && cd ~/apps
git clone <your-repo-url> chef
cd chef
```

## 3. Configure Environment Variables

Create a `.env` file (or export variables in your process manager later):

```bash
cat <<'ENV' > .env
# MongoDB connection URI
MONGODB_URI=mongodb://root:example@localhost:27018/?authSource=admin
MONGODB_DATABASE=chef
MONGODB_USER_COLLECTION=users
MONGODB_RECIPE_COLLECTION=recipes

# JWT settings
JWT_SECRET_KEY=replace-with-strong-secret
JWT_ALGORITHM=HS256
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=60

# CORS
CORS_ORIGINS=http://localhost:5173

# Gemini configuration
GEMINI_API_KEY=your-gemini-api-key
GEMINI_MODEL_NAME=models/gemini-1.5-flash
ENV
```

Adjust values to match your environment. When using `.env`, configure your process
manager (e.g., systemd) to load it or source it manually before running Uvicorn.

## 4. Start MongoDB with Docker Compose

```bash
sudo docker-compose up -d mongodb
```

Verify the container:

```bash
sudo docker ps
```

## 5. Create and Activate a Virtual Environment

```bash
python3.10 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

## 6. Generate OpenAPI Schema (optional)

```bash
python -c "import json; from app.main import app; print(json.dumps(app.openapi(), indent=2))" > api-schema.json
```

## 7. Run Database Migrations (N/A)

The service does not include explicit migrations. MongoDB collections and indexes
are created on startup.

## 8. Launch the FastAPI App

### Development (hot reload)
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Production with Uvicorn/Gunicorn

Create a `gunicorn.conf.py` if desired, then run:

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

For production, supervise with `systemd` or `pm2`.

#### Example systemd Service

Create `/etc/systemd/system/chef.service`:

```ini
[Unit]
Description=Chef API
After=network.target docker.service
Requires=docker.service

[Service]
User=ubuntu
WorkingDirectory=/home/ubuntu/apps/chef
EnvironmentFile=/home/ubuntu/apps/chef/.env
ExecStart=/home/ubuntu/apps/chef/.venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

Then enable and start:

```bash
sudo systemctl daemon-reload
sudo systemctl enable chef
sudo systemctl start chef
sudo systemctl status chef
```

## 9. Reverse Proxy with Nginx (optional)

Install Nginx:

```bash
sudo apt install -y nginx
```

Create `/etc/nginx/sites-available/chef`:

```nginx
server {
    listen 80;
    server_name example.com;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

Enable the site and restart Nginx:

```bash
sudo ln -s /etc/nginx/sites-available/chef /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
```

For HTTPS, use certbot (`sudo apt install certbot python3-certbot-nginx`).

## 10. Logging and Monitoring

Logs from uvicorn appear in `journalctl -u chef`. For structured logging or metrics,
integrate tools like Prometheus or Stackdriver.

## 11. Updating the Service

```bash
cd ~/apps/chef
git pull
source .venv/bin/activate
pip install -r requirements.txt
sudo systemctl restart chef
```

## Troubleshooting

- MongoDB connection failures: check `docker ps` and container logs (`docker logs chef-mongodb`).
- JWT errors: confirm `JWT_SECRET_KEY` is set.
- Gemini extraction issues: ensure `GEMINI_API_KEY` and model name are valid and outbound
  network access to Google’s API is allowed.
- CORS: update `CORS_ORIGINS` to include your frontend domains.
- Python/OpenSSL warnings: Ubuntu repositories ship OpenSSL 3.x which is compatible with
  urllib3 v2; ensure the server’s python builds against the system OpenSSL.

---

You should now have Chef API running on Ubuntu with MongoDB via Docker, optional Gemini
integration, and an optional nginx reverse proxy. Adjust the steps to fit your
infrastructure tooling as needed.
