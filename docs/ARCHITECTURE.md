# Technical Architecture: MILLIE Creator Second Brain

This document provides a deep-dive walkthrough of the engineering, data models, and processing pipelines backing the **MILLIE** creator second brain platform.

---

## 1. System Design

MILLIE is designed as a lightweight, cohesive single-server application containing a **FastAPI backend** and a **responsive Single Page Application (SPA) frontend** served through standard HTTP endpoints. The system utilizes **SQLite** as its relational database core and runs CPU-bound OCR and vector similarity engines in parallel.

```mermaid
graph TD
    subgraph Client Viewport
        UI[SPA Dashboard: Desktop/Mobile] -->|Fetch Requests| API[FastAPI Routing Layer]
    end

    subgraph FastAPI Backend Server
        API -->|Database Operations| Session[SQLAlchemy DB Session]
        API -->|File Uploads| FileStore[Uploads Storage]
        API -->|Grounded Prompt Queries| LLM[OpenAI / Gemini / OpenRouter Client]
        
        Session --> DB[(SQLite Database)]
        
        subgraph OCR Pipeline
            FileStore --> FileType{File Extension?}
            FileType -->|Images| EasyOCR[EasyOCR Core Engine]
            FileType -->|Images Fallback| Tesseract[Tesseract OCR Fallback]
            FileType -->|PDF Documents| PyPDF[PyPDF Text Extractor]
        end
        
        subgraph Semantic Vector Engine
            EasyOCR --> Embedder[LLM Embedding Generator]
            PyPDF --> Embedder
            Embedder --> Matcher[Cosine Similarity Scorer]
        </div>

        subgraph Background Posting Daemon
            Worker[Asynchronous Thread Scheduler] -->|Reads scheduled queue| DB
            Worker -->|Direct Bot API calls| Telegram[Telegram Bot Gateway]
        end
    end
```

---

## 2. Ingestion & OCR Pipeline

When files are uploaded or screenshots are captured, MILLIE routes them through a modular OCR pipeline built inside `ocr.py`:

```mermaid
sequenceDiagram
    participant UI as SPA Client
    participant API as FastAPI Ingest Endpoint
    participant OCR as OCR Pipeline (ocr.py)
    participant DB as SQLite Relational Core

    UI->>API: POST /api/ingest (File Upload + metadata)
    API->>API: Generate unique secure UUID filename
    API->>OCR: Execute run_ocr_pipeline(file_path)
    alt Extension is PDF
        OCR->>OCR: Run pypdf text extraction
    else Extension is Image (PNG/JPG)
        alt EasyOCR is available
            OCR->>OCR: Execute EasyOCR reader (PyTorch CPU)
        else EasyOCR import fails
            OCR->>OCR: Execute PyTesseract image fallback
        end
    end
    OCR-->>API: Return extracted plain text string
    API->>API: Generate embedding float list via LLM API (if keys exist)
    API->>DB: Write ContentSource entry (text, embedding, metadata)
    DB-->>API: Commit successful
    API-->>UI: Return Ingest Status (Success JSON)
```

---

## 3. RAG & Semantic Search Pipeline

MILLIE resolves complex semantic queries (e.g. *"Show discipline hooks"*) by executing real-time vector calculations directly in memory:

```mermaid
graph TD
    Query[User Search Query] -->|POST /api/search| API[FastAPI Endpoint]
    API -->|Fetch Query Embedding| Embed[LLM Embedding Provider API]
    Embed -->|Return 1536d / 768d Vector| API
    API -->|Fetch database records| DB[(SQLite: ContentSource Tables)]
    DB -->|Read embedded float arrays| API
    API -->|Iterate & Score| Calc[Numpy Cosine Similarity Scorer]
    Calc -->|Formula: Dot product / Norm multiplication| Rank[Rank top-K matches]
    Rank -->|Return matched JSON with citations| UI[SPA Library Grid Feed]
```

---

## 4. Telegram Posting Scheduler & Queue Engine

MILLIE maintains a thread-safe, single-worker schedule dispatcher that checks the relational database queue every 10 seconds. This avoids double-posting race conditions completely:

```mermaid
loop Every 10 Seconds
    Scheduler->>DB: Query ScheduledPost (status='scheduled' and post_at <= now)
    alt Due posts found
        Scheduler->>DB: Lock status to 'posting' & commit (Prevent parallel picking)
        Scheduler->>TelegramAPI: POST /sendMessage (Bot token + chat ID)
        alt API returns HTTP 200
            TelegramAPI-->>Scheduler: Message published successfully
            Scheduler->>DB: Set status to 'posted' & log published_at timestamp
        else API returns Error
            TelegramAPI-->>Scheduler: Send message failed (character limits or token issue)
            Scheduler->>DB: Set status to 'failed' & log error message details
        end
    end
    
    Scheduler->>DB: Query PostingQueue (status='approved' order by created_at asc)
    alt Approved queue items found
        Scheduler->>DB: Lock status to 'posting' & commit
        Scheduler->>TelegramAPI: POST /sendMessage
        Scheduler->>DB: Set status to 'posted' / 'failed' based on outcome
    end
end
```

---

## 5. Relational Database Schema Mappings

We map all entities directly within SQLite using SQLAlchemy:

```
+-----------------------------------------------------------+
|                       bookmarks                           |
+-----------------------------------------------------------+
| id (PK) | tweet_id (Index) | tweet_url | author_handle   |
| author_name | tweet_text | created_at | captured_at      |
| source_url                                                |
+-----------------------------------------------------------+
                             |
                             | (Linked Context)
                             v
+-----------------------------------------------------------+
|                    content_sources                        |
+-----------------------------------------------------------+
| id (PK) | source_type | source_url | title | text        |
| embedding_json | original_metadata_json | created_at      |
+-----------------------------------------------------------+

+-----------------------------------------------------------+
|                   telegram_channels                       |
+-----------------------------------------------------------+
| id (PK) | channel_name | chat_id (Unique) | type          |
| is_active | created_at                                    |
+-----------------------------------------------------------+
                             |
                             | (CASCADE FK chat_id)
                             v
+-----------------------------------------------------------+
|                     posting_queue                         |
+-----------------------------------------------------------+
| id (PK) | content | media_url | status | created_at      |
| published_at | error_message | channel_id (FK)            |
+-----------------------------------------------------------+
                             |
                             | (SET NULL FK queue_item_id)
                             v
+-----------------------------------------------------------+
|                    scheduled_posts                        |
+-----------------------------------------------------------+
| id (PK) | queue_item_id (FK) | content | channel_id (FK)  |
| post_at | status | created_at                             |
+-----------------------------------------------------------+
```
