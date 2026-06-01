# Changelog: MILLIE Creator Second Brain

All notable changes to the **MILLIE** project will be documented in this file.

---

## [1.0.0] - 2026-06-01 (Initial Open Source Release)

### Added
- **SaaS Layout Redesign**: Re-engineered visual identity featuring an Outfit/Inter visual hierarchy, Deep Dark space color scheme, clean structured cards, and micro-animations. Glassmorphism was completely removed.
- **Unified Web Application**: Pivoted from a browser extension to a mobile-responsive Single Page Application served cleanly via FastAPI.
- **Camera/File Dropzone Ingestion**: Native mobile camera triggers and desktop drag-and-drop file ingestion support for screenshots, documents, and images.
- **Local OCR Parser**: Added an image text extraction pipeline utilizing `easyocr` (English model cache loaded during Docker build) with a robust `pytesseract` fallback.
- **Academic/Business PDF Text Ingestion**: Integrated fast document parsing via `pypdf` readers.
- **Telegram Bot Webhook posting**: Connected bot webhook configurations, scheduled publishing calendars, and custom posting queues.
- **Background Scheduler Daemon**: Thread-safe database posting scheduler that runs check loops every 10 seconds.
- **Transactional State Locking**: Implemented `"posting"` status locks preventing parallel Telegram API posting race conditions.
- **Comprehensive Documentation**: Generated `README.md`, `docs/ARCHITECTURE.md`, `docs/API.md`, `DEPLOYMENT.md`, `AUTHOR.md`, `ROADMAP.md`, and `.github/` folder assets.

### Changed
- Refactored all internal naming variables, strings, manifests, and documentation schemas from BookmarkBrain to **MILLIE**.
- Overhauled `.gitignore` and `.env.example` configurations to protect keys and databases.
