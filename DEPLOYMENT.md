# Deployment Guide: MILLIE Creator Second Brain

This document provides step-by-step production deployment instructions for **MILLIE** across various server architectures, self-hosting environments, and cloud platforms.

---

## 1. Local Development / Bare-Metal Hosting

Deploying directly on a Windows/macOS/Linux system is fast and simple. Ensure you have **Python 3.10+** installed.

### Step 1: Install Binary OCR Dependencies
If you plan to utilize PyTesseract as your fallback OCR, you must install the Tesseract binary:
- **Ubuntu/Debian**:
  ```bash
  sudo apt-get update
  sudo apt-get install -y tesseract-ocr libgl1-mesa-glx
  ```
- **macOS (Homebrew)**:
  ```bash
  brew install tesseract
  ```
- **Windows**:
  Download and run the installer from [UB Mannheim Tesseract](https://github.com/UB-Mannheim/tesseract/wiki). MILLIE will automatically search common Windows paths (e.g. `C:\Program Files\Tesseract-OCR\tesseract.exe`) on launch.

### Step 2: Install Python Packages & Initialize Database
```bash
pip install -r server/requirements.txt
python server/init_db.py
```

### Step 3: Run FastAPI
Start the server using `uvicorn`:
```bash
cd server
uvicorn app:app --host 0.0.0.0 --port 8000
```
Open `http://localhost:8000` in your web browser.

---

## 2. Docker & Docker Compose (Recommended)

Docker isolates PyTorch, OpenCV, and Tesseract systems automatically without any host OS changes.

### Run with one command:
```bash
docker-compose up --build -d
```

The `docker-compose.yml` mounts a persistent storage volume to `./server/data`. This keeps your SQLite database (`second_brain.db`), uploaded files (`uploads/`), and active bot token keys persistent across builds.

---

## 3. Linux VPS Self-Hosting (systemd & Nginx)

For robust production self-hosting on a DigitalOcean droplet, Linode, AWS EC2, or standard VPS, configure a `systemd` daemon and Nginx reverse proxy.

### Step 1: Clone Repository and Build Virtual Environment
```bash
cd /var/www
git clone https://github.com/ayushkulkarni/millie.git
cd millie
python3 -m venv venv
source venv/bin/activate
pip install -r server/requirements.txt
python server/init_db.py
```

### Step 2: Configure Systemd Daemon
Create a systemd unit file to keep the Python application running forever in the background.

```bash
sudo nano /etc/systemd/system/millie.service
```

Paste the following configurations:
```ini
[Unit]
Description=MILLIE Creator Second Brain Service
After=network.target

[Service]
User=www-data
WorkingDirectory=/var/www/millie/server
ExecStart=/var/www/millie/venv/bin/uvicorn app:app --host 127.0.0.1 --port 8000
Restart=always

[Install]
WantedBy=multi-user.target
```

Enable and start the service:
```bash
sudo systemctl daemon-reload
sudo systemctl enable millie
sudo systemctl start millie
```

### Step 3: Configure Nginx Reverse Proxy
To securely access MILLIE over port 80/443 (HTTP/HTTPS):

```bash
sudo nano /etc/nginx/sites-available/millie
```

Paste the following server block config:
```nginx
server {
    listen 80;
    server_name yourdomain.com;

    # Maximum file upload size for PDFs/Screenshots
    client_max_body_size 20M;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

Enable Nginx config and restart:
```bash
sudo ln -s /etc/nginx/sites-available/millie /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
```

Use `certbot` to add SSL/HTTPS:
```bash
sudo apt-get install python3-certbot-nginx
sudo certbot --nginx -d yourdomain.com
```

---

## 4. Render (Cloud Deployment)

Render is great for containerized SQLite applications.

### Steps:
1. Connect your MILLIE GitHub repository to Render.
2. Select **New Web Service**.
3. Configure settings:
   - **Language**: `Docker`
   - **Instance Type**: `Starter` (recommended to handle easyocr/PyTorch requirements smoothly).
4. Add a **Persistent Disk** (Volume) to prevent database resets:
   - **Mount Path**: `/app/server/data`
   - **Size**: `2GB` or larger.
5. Click deploy. Render will automatically build the Dockerfile and expose a secure public URL.

---

## 5. Railway (Cloud Deployment)

Railway supports automated Docker deployment out-of-the-box.

### Steps:
1. Create a new project on Railway.
2. Select **Deploy from GitHub repository** and link your MILLIE repo.
3. Railway will detect the root `Dockerfile` and compile the container.
4. Add a **Volume Mount** mapping `/app/server/data` to ensure SQLite data persists across server cycles.
5. Set environment variable:
   - `PORT=8000`
6. Expose a public domain via Railway settings and open the link!
