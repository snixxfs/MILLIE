# MILLIE REST API Specifications

This document provides a comprehensive API reference for all endpoints exposed by the **MILLIE** creator second brain backend. 

* **Base URL**: `http://localhost:8000`
* **Content-Type**: Form-data (`multipart/form-data`) or Application JSON.

---

## 1. Knowledge Library & Ingestion Endpoints

### Ingest Custom Content (Image File, PDF, Link)
Runs the local OCR parser on screenshots/images, parses PDFs, or imports notes. Computes embeddings if provider configurations are supplied.

* **Route**: `POST /api/ingest`
* **Format**: `multipart/form-data`
* **Parameters**:
  * `source_type` (string, required): `"screenshot" | "image" | "pdf" | "instagram" | "telegram_forward" | "manual"`
  * `title` (string, optional): Display name for the asset.
  * `raw_text` (string, optional): Input note text if upload is manual.
  * `file` (binary file, optional): PNG, JPG, or PDF file upload.
  * `source_url` (string, optional): Original reference link (e.g., Instagram post URL).
  * `provider` (string, optional): AI provider (`"openai" | "google" | "openrouter"`).
  * `api_key` (string, optional): AI credentials token.
  * `model` (string, optional): Embedding model name.

* **cURL Example**:
  ```bash
  curl -X POST http://localhost:8000/api/ingest \
    -F "source_type=screenshot" \
    -F "file=@/Users/ayush/Desktop/notes.png" \
    -F "provider=openai" \
    -F "api_key=sk-proj-..." \
    -F "model=text-embedding-3-small"
  ```
* **Success Response (200 OK)**:
  ```json
  {
    "ok": true,
    "id": 14,
    "title": "notes.png",
    "text": "Extracted text from the screenshot image using local OCR engine...",
    "vectorized": true
  }
  ```

---

### Sync Timeline Bookmarks
Ingests scraped bookmark dumps securely into the database.

* **Route**: `POST /api/sync-bookmarks`
* **Format**: `application/json`
* **Request Body**:
  ```json
  [
    {
      "tweet_id": "1234567890",
      "tweet_url": "https://x.com/username/status/1234567890",
      "author_handle": "username",
      "author_name": "Creator Name",
      "tweet_text": "Marketing hooks you must know in 2026...",
      "created_at": "2026-02-22T12:00:00Z",
      "source_url": "https://x.com/i/bookmarks"
    }
  ]
  ```
* **cURL Example**:
  ```bash
  curl -X POST http://localhost:8000/api/sync-bookmarks \
    -H "Content-Type: application/json" \
    -d '[{"tweet_id":"1234","tweet_text":"Startup ideas"}]'
  ```
* **Success Response (200 OK)**:
  ```json
  {
    "ok": true,
    "added": 1,
    "updated": 0
  }
  ```

---

### Search Second Brain Knowledge Base
Performs semantic vector searches (cosine similarity) if keys are provided, falling back to keyword searches.

* **Route**: `POST /api/search`
* **Format**: `multipart/form-data`
* **Parameters**:
  * `query` (string, required): Natural language search string (e.g. `"scaling frameworks"`).
  * `provider` (string, optional): Selected AI provider.
  * `api_key` (string, optional): Credentials token.
  * `model` (string, optional): Embedding model.
  * `limit` (int, optional): Max results to return (default is `10`).

* **cURL Example**:
  ```bash
  curl -X POST http://localhost:8000/api/search \
    -F "query= discipline hooks" \
    -F "provider=openrouter" \
    -F "api_key=sk-or-..." \
    -F "model=google/gemini-embedding-001"
  ```
* **Success Response (200 OK)**:
  ```json
  {
    "ok": true,
    "mode": "semantic",
    "items": [
      {
        "id": 4,
        "type": "screenshot",
        "title": "discipline.png",
        "url": null,
        "text": "Extracted text content regarding discipline and hooks...",
        "score": 0.8423,
        "created_at": "2026-06-01T17:15:30Z"
      }
    ]
  }
  ```

---

### List All Library Assets
* **Route**: `GET /api/library`
* **Success Response (200 OK)**:
  ```json
  {
    "ok": true,
    "items": [
      {
        "db_id": "src_12",
        "id": 12,
        "type": "screenshot",
        "title": "notes.png",
        "url": null,
        "text": "Screenshot note text...",
        "created_at": "2026-06-01T17:10:00Z"
      }
    ]
  }
  ```

---

### Delete Library Asset
* **Route**: `DELETE /api/library/{db_id}` (e.g. `/api/library/src_12` or `/api/library/bm_4`)
* **Success Response (200 OK)**:
  ```json
  {
    "ok": true
  }
  ```

---

## 2. Telegram Bot & Scheduler Endpoints

### Connect Bot to Channel/Group
* **Route**: `POST /api/telegram/connect`
* **Format**: `multipart/form-data`
* **Parameters**:
  * `bot_token` (string, required): HTTP API Bot token from `@BotFather`.
  * `chat_id` (string, required): Target chat handle (e.g. `@mychannel` or `-100123456789`).
  * `channel_name` (string, required): Display title.
  * `channel_type` (string, optional): `"channel"` (default) or `"group"`.

* **Success Response (200 OK)**:
  ```json
  {
    "ok": true,
    "message": "Successfully connected to 'Marketing Hub Channel'"
  }
  ```

---

### Save Bot Token Securely
Saves active tokens in the server configuration space so the background scheduling loop can access them.

* **Route**: `POST /api/telegram/token`
* **Parameters**:
  * `bot_token` (string, required): Token credentials.
* **Success Response (200 OK)**:
  ```json
  { "ok": true }
  ```

---

### AI Draft Generation Studio
Extracts contextual grounded records from vector data, queries the LLM provider, and outputs drafts.

* **Route**: `POST /api/telegram/generate`
* **Parameters**:
  * `prompt` (string, required): Text instructions.
  * `type` (string, required): `"post" | "carousel" | "thread"`
  * `provider` (string, required) / `api_key` (string, required) / `model` (string, required)

* **Success Response (200 OK)**:
  ```json
  {
    "ok": true,
    "content": "⚡ TOP 3 ACTIONS FOR CREATORS ⚡\n\n1. Capture ideas instantly [1]\n..."
  }
  ```

---

### Publish Message Directly to Telegram
* **Route**: `POST /api/telegram/publish`
* **Parameters**:
  * `content` (string, required): Post text body.
  * `channel_id` (int, required): Target channel record database ID.
  * `bot_token` (string, required): Token.
* **Success Response (200 OK)**:
  ```json
  { "ok": true, "message": "Content successfully posted to Telegram!" }
  ```

---

### Add Post to Approval Queue
* **Route**: `POST /api/telegram/queue`
* **Parameters**:
  * `content` (string, required)
  * `channel_id` (int, required)
  * `status` (string, optional): `"pending_approval" | "approved"`
* **Success Response (200 OK)**:
  ```json
  { "ok": true, "id": 8 }
  ```

---

### Approve and Release Queued Post
Sets item's status to `"posting"` (locking it transactionally), executes the API call, and updates status to `"posted"`.

* **Route**: `POST /api/telegram/queue/{id}/approve`
* **Parameters**:
  * `bot_token` (string, required)
* **Success Response (200 OK)**:
  ```json
  { "ok": true }
  ```

---

### Schedule Post
Schedules an automatic release.

* **Route**: `POST /api/telegram/schedule`
* **Parameters**:
  * `content` (string, required)
  * `channel_id` (int, required)
  * `post_at` (string, required): Target release date in ISO format (`"YYYY-MM-DDTHH:MM:SSZ"`).
  * `bot_token` (string, required)
* **Success Response (200 OK)**:
  ```json
  {
    "ok": true,
    "id": 3,
    "scheduled_at": "2026-06-02T12:00:00.000Z"
  }
  ```

---

## 3. Error Handling

MILLIE uses standard HTTP status codes:
* **400 Bad Request**: Missing mandatory forms, parameters, or invalid JSON.
* **404 Not Found**: Record database identifier not found.
* **500 Internal Server Error**: Downstream external API communication block (e.g. OpenAI service offline) or SQLite transaction lock. Errors return structured descriptions:
  ```json
  {
    "detail": "Detailed explanation of the backend block..."
  }
  ```
