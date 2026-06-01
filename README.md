# MILLIE — AI-Powered Creator Second Brain

### Capture. Understand. Publish.

[![Open Source License](https://img.shields.io/badge/License-MIT-emerald.svg)](LICENSE)
[![Python Version](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](server/requirements.txt)
[![Docker Support](https://img.shields.io/badge/Docker-Supported-turquoise.svg)](docker-compose.yml)

**MILLIE** is a professional, production-grade AI-powered creator second brain designed for creators, builders, developers, researchers, and operators. Built by **[Ayush Kulkarni](AUTHOR.md)**, the system helps you convert screenshots, academic/business PDFs, X/Reddit bookmarks, image files, Instagram links, and text notes into structured, searchable knowledge, which you can easily edit, schedule, and publish directly to your **Telegram** channels and groups.

---

## 📸 Screenshots

### 1. Modern SaaS UI Dashboard (Linear Inspired)
*Flat, premium slate workspace panels featuring high-contrast Outfit typography and clean borders.*
![MILLIE Workspace Panel](assets/dashboard_mockup.png)

### 2. Live Telegram Preview Chat
*A simulated chat bubble interface rendering live HTML/Markdown post drafts before distribution.*
![MILLIE Telegram Preview](assets/telegram_studio_mockup.png)

---

## ⚡ Core Features

1. **📥 Ingestion & Local OCR Engine**: Upload screenshots, images, academic/business PDFs, and text snippets. MILLIE runs a local, privacy-centric **EasyOCR** OCR pipeline (with a **Tesseract OCR** fallback) to extract texts immediately without paid APIs.
2. **🔍 RAG & Semantic Vector Search**: Embeds ingested content using OpenAI, Google Gemini, or OpenRouter embedding APIs. You can perform natural language search queries like *"Show all scaling startup frameworks"* or *"Find discipline hooks"* using real-time cosine vector calculations in Python.
3. **🎨 Telegram Studio**: Ground generations inside your Second Brain knowledge base. Formulates premium Telegram posts, slide-carousels, or thread structures, rendering them in a beautiful Telegram mock chat preview box.
4. **📅 Automated Scheduling & Posting Queue**: Add posts to an approval queue (`pending_approval`), approve them, or schedule them for a specific future date and time. An asynchronous background scheduler worker runs in a separate thread, auto-publishing items when due.
5. **📱 Mobile Responsive bottom-bar**: Adapts cleanly to any viewport. On mobile devices, the workspace sidebar collapses into an anchored, beautiful glassmorphism bottom-bar navigation (supporting camera image uploads directly on the go!).

---

## 🏗️ Technical Architecture

```mermaid
graph TD
    Client[Web & Mobile Browser] -->|REST API| Server[FastAPI Server]
    Server -->|SQLite Connection| DB[(SQLite Database)]
    Server -->|OCR Processor| OCR[EasyOCR / Tesseract]
    Server -->|PDF Parser| PDF[PyPDF Reader]
    Server -->|Embeddings & Chat APIs| LLM[OpenAI / Gemini / OpenRouter]
    Server -->|Bot Queue Worker| Workers[Thread posting Scheduler]
    Workers -->|Bot Send API| TG[Telegram Groups & Channels]
```

To review the comprehensive system design and component flows, see the [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) guide.

---

## 🚀 Quick Start (Local Machine)

MILLIE is designed with zero complex system dependencies. You can run the entire frontend and backend together with a single command.

### Step 1: Install Python dependencies
Ensure you have Python 3.10+ installed. Install python packages:
```bash
pip install -r server/requirements.txt
```

### Step 2: Initialize Database and Start Server
Initialize SQLite tables:
```bash
python server/init_db.py
```

Start the FastAPI application:
```bash
cd server
uvicorn app:app --reload --host 0.0.0.0 --port 8000
```
Open `http://localhost:8000` in your web browser.

---

## 🐳 Docker Deployment (Recommended)

Docker packages all system binary dependencies for Tesseract, OpenCV, and PyTorch inside a single self-contained environment.

### Run with Docker Compose:
Open a terminal in the root directory and run:
```bash
docker-compose up --build
```
This maps port `8000` and configures a persistent mount volume to `./server/data` to keep your local database and uploads completely safe between builds.

---

## ⚙️ Configuration & Setup

### 1. Telegram Bot Bot Setup
1. Message `@BotFather` on Telegram and create a new bot using `/newbot`.
2. Copy the **HTTP API Token** credentials.
3. Add your bot as an **Administrator** in your target Telegram Channel or Group.
4. Paste the Token and Chat ID (e.g. `@mychannel` or `-100123456789`) in the settings panel inside MILLIE to connect your bot!

### 2. Environment Variables (.env)
You can configure a local environment file in `server/.env` based on the [server/.env.example](server/.env.example) template:
```env
PORT=8000
TELEGRAM_BOT_TOKEN=your_bot_token_here
DATABASE_URL=sqlite:///./data/second_brain.db
```

---

## 🗺️ Product Roadmap

See the detailed future feature list and milestones in the [ROADMAP.md](ROADMAP.md) file.

---

## 🤝 Contribution Guidelines

We welcome contributions from developers, operators, designers, and writers! Review our [CONTRIBUTING.md](CONTRIBUTING.md) to understand style guidelines, coding patterns, and pull request procedures.

---

## 📜 MIT License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## 👤 Built & Maintained by
**Ayush Kulkarni**  
*Lead Developer & Product Architect of MILLIE*  
* [GitHub Profile](https://github.com/ayushkulkarni)
* [LinkedIn](https://linkedin.com/in/ayushkulkarni)
