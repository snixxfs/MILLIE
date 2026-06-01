import os
import json
import asyncio
import datetime
import threading
import httpx
import numpy as np
from fastapi import FastAPI, Depends, UploadFile, File, Form, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from typing import List, Optional

# Import DB and OCR
from db import (
    get_db,
    SessionLocal,
    Bookmark,
    ContentSource,
    TelegramChannel,
    PostingQueue,
    ScheduledPost
)
from ocr import run_ocr_pipeline

app = FastAPI(title="MILLIE API")

# Enable CORS for Chrome Extension and general development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Shared httpx client
client = httpx.AsyncClient(timeout=30.0)

# Make sure upload folders exist
UPLOAD_DIR = "./data/uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

# Helper: Compute cosine similarity
def get_cosine_similarity(v1, v2):
    if not v1 or not v2:
        return 0.0
    arr1 = np.array(v1, dtype=float)
    arr2 = np.array(v2, dtype=float)
    if arr1.shape != arr2.shape:
        return 0.0
    dot = np.dot(arr1, arr2)
    norm1 = np.linalg.norm(arr1)
    norm2 = np.linalg.norm(arr2)
    if norm1 == 0.0 or norm2 == 0.0:
        return 0.0
    return float(dot / (norm1 * norm2))

# ==========================================
# LLM & EMBEDDINGS PROVIDER ADAPTERS
# ==========================================

async def generate_embeddings_api(texts: List[str], provider: str, api_key: str, model: str) -> List[List[float]]:
    """
    Calls the embedding API of the selected provider.
    """
    if not api_key:
        raise HTTPException(status_code=400, detail=f"Missing API key for provider '{provider}'. Please save it in settings.")
    
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    
    try:
        if provider == "openai":
            res = await client.post(
                "https://api.openai.com/v1/embeddings",
                headers=headers,
                json={"input": texts, "model": model or "text-embedding-3-small"}
            )
            res.raise_for_status()
            data = res.json()
            return [item["embedding"] for item in data["data"]]
            
        elif provider == "openrouter":
            res = await client.post(
                "https://openrouter.ai/api/v1/embeddings",
                headers=headers,
                json={"input": texts, "model": model or "google/gemini-embedding-001"}
            )
            res.raise_for_status()
            data = res.json()
            return [item["embedding"] for item in data["data"]]
            
        elif provider == "google":
            # Google uses API key in URL query parameter
            embeddings = []
            for text in texts:
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{model or 'gemini-embedding-001'}:embedContent?key={api_key}"
                res = await client.post(
                    url,
                    json={
                        "model": f"models/{model or 'gemini-embedding-001'}",
                        "content": {"parts": [{"text": text}]}
                    }
                )
                res.raise_for_status()
                data = res.json()
                embeddings.append(data["embedding"]["values"])
            return embeddings
            
    except Exception as e:
        print(f"Embedding API call failed: {e}")
        raise HTTPException(status_code=502, detail=f"Embedding generation failed: {str(e)}")
        
    raise HTTPException(status_code=400, detail="Unsupported embedding provider.")


async def run_chat_completion_api(messages: List[dict], provider: str, api_key: str, model: str) -> str:
    """
    Calls the chat completions API of the selected provider.
    """
    if not api_key:
        raise HTTPException(status_code=400, detail=f"Missing API key for provider '{provider}'. Please save it in settings.")
    
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    
    try:
        if provider == "openai":
            res = await client.post(
                "https://api.openai.com/v1/chat/completions",
                headers=headers,
                json={"messages": messages, "model": model or "gpt-4o-mini"}
            )
            res.raise_for_status()
            return res.json()["choices"][0]["message"]["content"]
            
        elif provider == "openrouter":
            res = await client.post(
                "https://openrouter.ai/api/v1/chat/completions",
                headers=headers,
                json={"messages": messages, "model": model or "openai/gpt-4o-mini"}
            )
            res.raise_for_status()
            return res.json()["choices"][0]["message"]["content"]
            
        elif provider == "google":
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model or 'gemini-3.1-flash-lite-preview'}:generateContent?key={api_key}"
            # Translate message history format
            contents = []
            for msg in messages:
                role = "model" if msg["role"] == "assistant" else "user"
                # Handle system message by prepending it or passing it in google system instruction
                contents.append({
                    "role": role,
                    "parts": [{"text": msg["content"]}]
                })
            
            res = await client.post(url, json={"contents": contents})
            res.raise_for_status()
            return res.json()["candidates"][0]["content"]["parts"][0]["text"]
            
    except Exception as e:
        print(f"Chat API call failed: {e}")
        raise HTTPException(status_code=502, detail=f"LLM API request failed: {str(e)}")
        
    raise HTTPException(status_code=400, detail="Unsupported chat provider.")

# ==========================================
# API ENDPOINTS
# ==========================================

# 1. Settings management (reusing browser storage configuration style)
@app.get("/api/settings")
def get_settings():
    # Frontend handles saving settings to browser localstorage. 
    # Frontend will pass API keys and configurations in request headers / body.
    return {"ok": True}


# 2. Sync / add X bookmarks
@app.post("/api/sync-bookmarks")
def sync_bookmarks(bookmarks: List[dict], db: Session = Depends(get_db)):
    added_count = 0
    updated_count = 0
    
    for item in bookmarks:
        tweet_id = item.get("tweet_id")
        tweet_url = item.get("tweet_url")
        if not tweet_id and not tweet_url:
            continue
            
        # Search by tweet_id or tweet_url
        existing = db.query(Bookmark).filter(
            (Bookmark.tweet_id == tweet_id) if tweet_id else (Bookmark.tweet_url == tweet_url)
        ).first()
        
        if existing:
            existing.author_handle = item.get("author_handle", existing.author_handle)
            existing.author_name = item.get("author_name", existing.author_name)
            existing.tweet_text = item.get("tweet_text", existing.tweet_text)
            existing.source_url = item.get("source_url", existing.source_url)
            updated_count += 1
        else:
            new_bookmark = Bookmark(
                tweet_id=tweet_id,
                tweet_url=tweet_url,
                author_handle=item.get("author_handle"),
                author_name=item.get("author_name"),
                tweet_text=item.get("tweet_text"),
                created_at=item.get("created_at"),
                source_url=item.get("source_url")
            )
            db.add(new_bookmark)
            added_count += 1
            
    db.commit()
    return {"ok": True, "added": added_count, "updated": updated_count}


# 3. Content Ingestion (PDFs, Images, Screenshots, Links)
@app.post("/api/ingest")
async def ingest_content(
    source_type: str = Form(...),
    source_url: Optional[str] = Form(None),
    title: Optional[str] = Form(None),
    raw_text: Optional[str] = Form(None),
    file: Optional[UploadFile] = File(None),
    provider: Optional[str] = Form(None),
    api_key: Optional[str] = Form(None),
    model: Optional[str] = Form(None),
    db: Session = Depends(get_db)
):
    extracted_text = raw_text or ""
    metadata = {}
    
    # Process file uploads
    if file:
        import uuid
        # Extract safe alphanumeric characters and standard extensions
        safe_ext = os.path.splitext(file.filename)[1].lower()
        if safe_ext not in ['.png', '.jpg', '.jpeg', '.bmp', '.tiff', '.webp', '.pdf']:
            raise HTTPException(status_code=400, detail="Unsupported file format.")
            
        safe_base = "".join(c for c in os.path.splitext(file.filename)[0] if c.isalnum() or c in "._-").strip()
        if not safe_base:
            safe_base = "uploaded_file"
            
        secure_name = f"{uuid.uuid4()}_{safe_base}{safe_ext}"
        file_path = os.path.join(UPLOAD_DIR, secure_name)
        with open(file_path, "wb") as f:
            f.write(await file.read())
            
        # Trigger OCR / PDF parser pipeline
        extracted_text = run_ocr_pipeline(file_path)
        metadata["local_file_path"] = file_path
        metadata["original_filename"] = file.filename
        
    elif source_type == "instagram" and source_url:
        extracted_text = f"Instagram Post URL: {source_url}\n(Mocked Instagram Scrape content. Links indexed for second brain reference)"
        metadata["instagram_link"] = source_url
        
    elif source_type == "telegram_forward" and raw_text:
        extracted_text = raw_text
        metadata["telegram_forwarded"] = True

    # Generate Embeddings if provider and key are supplied
    embedding_vector = None
    if extracted_text and provider and api_key:
        try:
            # Reuses standard configuration
            embeddings = await generate_embeddings_api([extracted_text[:2000]], provider, api_key, model)
            if embeddings:
                embedding_vector = embeddings[0]
        except Exception as e:
            print(f"Skipping initial embedding due to error: {e}")
            
    # Create the ContentSource database entry
    content_src = ContentSource(
        source_type=source_type,
        source_url=source_url,
        title=title or file.filename if file else f"{source_type.title()} Content",
        extracted_text=extracted_text,
    )
    content_src.embedding = embedding_vector
    content_src.original_metadata = metadata
    
    db.add(content_src)
    db.commit()
    db.refresh(content_src)
    
    return {
        "ok": True, 
        "id": content_src.id, 
        "title": content_src.title, 
        "text": content_src.extracted_text,
        "vectorized": embedding_vector is not None
    }


# 4. Search Knowledge Library (Semantic & Keyword)
@app.post("/api/search")
async def search_knowledge(
    query: str = Form(...),
    provider: Optional[str] = Form(None),
    api_key: Optional[str] = Form(None),
    model: Optional[str] = Form(None),
    limit: int = Form(10),
    db: Session = Depends(get_db)
):
    query = query.strip()
    if not query:
        raise HTTPException(status_code=400, detail="Search query is required.")
        
    results = []
    
    # A. Semantic Vector Search (If API keys provided)
    if provider and api_key:
        try:
            query_vector = (await generate_embeddings_api([query], provider, api_key, model))[0]
            
            # Fetch all stored vectors
            sources = db.query(ContentSource).filter(ContentSource.embedding_json != None).all()
            for src in sources:
                similarity = get_cosine_similarity(query_vector, src.embedding)
                results.append({
                    "id": src.id,
                    "type": src.source_type,
                    "title": src.title,
                    "url": src.source_url,
                    "text": src.extracted_text,
                    "score": similarity,
                    "created_at": src.created_at.isoformat()
                })
                
            # Rank based on similarity score
            results = sorted(results, key=lambda x: x["score"], reverse=True)[:limit]
            return {"ok": True, "mode": "semantic", "items": results}
        except Exception as e:
            print(f"Semantic search failed, falling back to keyword search: {e}")
            
    # B. Keyword-only Fallback Search (Search ContentSource + Bookmarks)
    sources = db.query(ContentSource).all()
    bookmarks = db.query(Bookmark).all()
    
    terms = query.lower().split()
    matched = []
    
    for src in sources:
        haystack = f"{src.title or ''} {src.extracted_text or ''}".lower()
        score = sum(1 for term in terms if term in haystack)
        if score > 0:
            matched.append({
                "id": src.id,
                "type": src.source_type,
                "title": src.title,
                "url": src.source_url,
                "text": src.extracted_text,
                "score": float(score),
                "created_at": src.created_at.isoformat()
            })
            
    for b in bookmarks:
        haystack = f"{b.author_handle or ''} {b.tweet_text or ''}".lower()
        score = sum(1 for term in terms if term in haystack)
        if score > 0:
            matched.append({
                "id": b.id,
                "type": "bookmark",
                "title": f"Bookmark by @{b.author_handle}",
                "url": b.tweet_url,
                "text": b.tweet_text,
                "score": float(score),
                "created_at": b.captured_at.isoformat()
            })
            
    matched = sorted(matched, key=lambda x: x["score"], reverse=True)[:limit]
    return {"ok": True, "mode": "keyword", "items": matched}


# 5. List items in Library
@app.get("/api/library")
def get_library(db: Session = Depends(get_db)):
    sources = db.query(ContentSource).order_by(ContentSource.created_at.desc()).all()
    bookmarks = db.query(Bookmark).order_by(Bookmark.captured_at.desc()).all()
    
    items = []
    for src in sources:
        items.append({
            "db_id": f"src_{src.id}",
            "id": src.id,
            "type": src.source_type,
            "title": src.title,
            "url": src.source_url,
            "text": src.extracted_text[:500],
            "created_at": src.created_at.isoformat()
        })
    for b in bookmarks:
        items.append({
            "db_id": f"bm_{b.id}",
            "id": b.id,
            "type": "bookmark",
            "title": f"Saved Post from @{b.author_handle}",
            "url": b.tweet_url,
            "text": b.tweet_text,
            "created_at": b.captured_at.isoformat()
        })
        
    return {"ok": True, "items": sorted(items, key=lambda x: x["created_at"], reverse=True)}


# Delete Library item
@app.delete("/api/library/{db_id}")
def delete_library_item(db_id: str, db: Session = Depends(get_db)):
    if db_id.startswith("src_"):
        src_id = int(db_id.split("_")[1])
        item = db.query(ContentSource).filter(ContentSource.id == src_id).first()
        if item:
            db.delete(item)
    elif db_id.startswith("bm_"):
        bm_id = int(db_id.split("_")[1])
        item = db.query(Bookmark).filter(Bookmark.id == bm_id).first()
        if item:
            db.delete(item)
            
    db.commit()
    return {"ok": True}


# 6. Telegram Bot Connections
@app.post("/api/telegram/connect")
async def connect_telegram(
    bot_token: str = Form(...),
    chat_id: str = Form(...),
    channel_name: str = Form(...),
    channel_type: str = Form("channel"),
    db: Session = Depends(get_db)
):
    # Verify Bot Token and access by checking bot profile
    try:
        url = f"https://api.telegram.org/bot{bot_token}/getMe"
        res = await client.get(url)
        if res.status_code != 200:
            raise HTTPException(status_code=400, detail="Invalid Telegram Bot Token. Verify token credentials.")
            
        # Verify access in the chat_id group/channel
        url_chat = f"https://api.telegram.org/bot{bot_token}/getChat?chat_id={chat_id}"
        res_chat = await client.get(url_chat)
        if res_chat.status_code != 200:
            raise HTTPException(status_code=400, detail=f"Bot doesn't have access to Chat ID '{chat_id}'. Add bot as Administrator.")
            
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Bot validation failed: {str(e)}")

    existing = db.query(TelegramChannel).filter(TelegramChannel.chat_id == chat_id).first()
    if existing:
        existing.channel_name = channel_name
        existing.channel_type = channel_type
        existing.is_active = True
    else:
        new_channel = TelegramChannel(
            channel_name=channel_name,
            chat_id=chat_id,
            channel_type=channel_type,
            is_active=True
        )
        db.add(new_channel)
        
    db.commit()
    return {"ok": True, "message": f"Successfully connected to '{channel_name}'"}


@app.get("/api/telegram/channels")
def get_telegram_channels(db: Session = Depends(get_db)):
    channels = db.query(TelegramChannel).filter(TelegramChannel.is_active == True).all()
    return {
        "ok": True, 
        "channels": [{"id": c.id, "name": c.channel_name, "chat_id": c.chat_id, "type": c.channel_type} for c in channels]
    }


# 7. AI Telegram Studio Generator
@app.post("/api/telegram/generate")
async def generate_telegram_content(
    prompt: str = Form(...),
    type: str = Form("post"), # "post", "carousel", "thread"
    provider: str = Form(...),
    api_key: str = Form(...),
    model: str = Form(...),
    db: Session = Depends(get_db)
):
    # A. Search related contextual knowledge from database to ground the prompt
    search_terms = prompt.strip().split()[:5]
    search_query = " ".join(search_terms)
    
    # Try semantic embedding first if key exists, else fallback to keyword
    context_text = ""
    try:
        query_vector = (await generate_embeddings_api([search_query], provider, api_key, model))[0]
        sources = db.query(ContentSource).filter(ContentSource.embedding_json != None).all()
        scored = []
        for src in sources:
            scored.append((src, get_cosine_similarity(query_vector, src.embedding)))
        scored = sorted(scored, key=lambda x: x[1], reverse=True)[:5]
        context_text = "\n\n".join([f"Source [{src.title}]:\n{src.extracted_text}" for src, _ in scored])
    except Exception:
        # Keyword-based context grounding
        sources = db.query(ContentSource).all()
        bookmarks = db.query(Bookmark).all()
        matched = []
        for src in sources:
            haystack = f"{src.title or ''} {src.extracted_text or ''}".lower()
            score = sum(1 for term in search_terms if term.lower() in haystack)
            if score > 0:
                matched.append(f"Source [{src.title}]:\n{src.extracted_text}")
        for bm in bookmarks:
            haystack = f"{bm.author_handle or ''} {bm.tweet_text or ''}".lower()
            score = sum(1 for term in search_terms if term.lower() in haystack)
            if score > 0:
                matched.append(f"Saved Post by @{bm.author_handle}:\n{bm.tweet_text}")
        context_text = "\n\n".join(matched[:5])

    # B. Construct dynamic instructions based on Content Formats
    if type == "carousel":
        format_rule = "Generate a carousel outline. Output a list of slides. Format each slide clearly as 'SLIDE 1: [Text]', 'SLIDE 2: [Text]' etc."
    elif type == "thread":
        format_rule = "Generate a Telegram Thread. Output a list of individual messages separated by '---' markers. Keep each message punchy and engaging."
    else:
        format_rule = "Generate a standard Telegram channel post. Use rich typography spacing, emojis, and professional formatting. Focus on high-value hooks."

    system_message = (
        "You are MILLIE, an expert AI-powered creator second brain. "
        "Create premium, viral Telegram content based strictly on the provided Second Brain saved knowledge. "
        f"{format_rule} Use emojis, bullet points, and highly engaging hooks."
    )
    
    user_prompt = (
        f"Grounded Context Information:\n{context_text}\n\n"
        f"Creator prompt request:\n{prompt}\n\n"
        "Generate the high quality content."
    )

    messages = [
        {"role": "system", "content": system_message},
        {"role": "user", "content": user_prompt}
    ]

    generated_content = await run_chat_completion_api(messages, provider, api_key, model)
    return {"ok": True, "content": generated_content}


# 8. Post Publishing, Scheduling and Queue
@app.post("/api/telegram/publish")
async def publish_telegram(
    content: str = Form(...),
    channel_id: int = Form(...),
    bot_token: str = Form(...),
    media_url: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db)
):
    channel = db.query(TelegramChannel).filter(TelegramChannel.id == channel_id).first()
    if not channel:
        raise HTTPException(status_code=404, detail="Connected Telegram channel not found.")
        
    chat_id = channel.chat_id
    
    try:
        url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
        payload = {
            "chat_id": chat_id,
            "text": content,
            "parse_mode": "HTML" # allows markdown/HTML tags
        }
        res = await client.post(url, json=payload)
        
        # Fallback to standard Markdown if HTML tags throw errors
        if res.status_code != 200:
            payload.pop("parse_mode")
            res = await client.post(url, json=payload)
            
        if res.status_code != 200:
            res_data = res.json()
            raise Exception(res_data.get("description", "Failed to send message."))
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Telegram publishing failed: {str(e)}")

    # Log into Queue as posted
    log = PostingQueue(
        content=content,
        status="posted",
        published_at=datetime.datetime.utcnow(),
        channel_id=channel_id
    )
    db.add(log)
    db.commit()
    
    return {"ok": True, "message": "Content successfully posted to Telegram!"}


@app.post("/api/telegram/queue")
def add_to_queue(
    content: str = Form(...),
    channel_id: int = Form(...),
    status: str = Form("pending_approval"), # "pending_approval" or "approved"
    db: Session = Depends(get_db)
):
    queue_item = PostingQueue(
        content=content,
        channel_id=channel_id,
        status=status
    )
    db.add(queue_item)
    db.commit()
    db.refresh(queue_item)
    return {"ok": True, "id": queue_item.id}


@app.get("/api/telegram/queue")
def get_queue(db: Session = Depends(get_db)):
    items = db.query(PostingQueue).order_by(PostingQueue.created_at.desc()).all()
    queue_list = []
    for item in items:
        queue_list.append({
            "id": item.id,
            "content": item.content,
            "status": item.status,
            "created_at": item.created_at.isoformat(),
            "published_at": item.published_at.isoformat() if item.published_at else None,
            "channel_name": item.channel.channel_name if item.channel else "All Channels",
            "channel_id": item.channel_id,
            "error": item.error_message
        })
    return {"ok": True, "queue": queue_list}


@app.post("/api/telegram/queue/{id}/approve")
async def approve_queue_item(id: int, bot_token: str = Form(...), db: Session = Depends(get_db)):
    item = db.query(PostingQueue).filter(PostingQueue.id == id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Queue item not found.")
        
    # Lock the item first to prevent auto-posting schedulers from double picking
    if item.status in ["posted", "posting"]:
        return {"ok": True, "info": "Item already processed or in progress."}
        
    item.status = "posting"
    db.commit()
        
    # Publish directly
    channel = item.channel
    if not channel:
        item.status = "failed"
        item.error_message = "No Telegram channel linked to this queued post."
        db.commit()
        raise HTTPException(status_code=400, detail="No Telegram channel linked to this queued post.")
        
    chat_id = channel.chat_id
    
    try:
        url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
        res = await client.post(url, json={"chat_id": chat_id, "text": item.content})
        if res.status_code != 200:
            res_data = res.json()
            raise Exception(res_data.get("description", "Failed to send message."))
            
        item.status = "posted"
        item.published_at = datetime.datetime.utcnow()
        item.error_message = None
        db.commit()
        return {"ok": True}
        
    except Exception as e:
        item.status = "failed"
        item.error_message = str(e)
        db.commit()
        raise HTTPException(status_code=500, detail=f"Telegram publishing failed: {str(e)}")


@app.delete("/api/telegram/queue/{id}")
def delete_queue_item(id: int, db: Session = Depends(get_db)):
    item = db.query(PostingQueue).filter(PostingQueue.id == id).first()
    if item:
        db.delete(item)
        db.commit()
    return {"ok": True}


# Schedule a post
@app.post("/api/telegram/schedule")
def schedule_post(
    content: str = Form(...),
    channel_id: int = Form(...),
    post_at: str = Form(...), # format: "YYYY-MM-DD HH:MM:SS" or ISO String
    bot_token: str = Form(...),
    db: Session = Depends(get_db)
):
    try:
        target_time = datetime.datetime.fromisoformat(post_at.replace("Z", "+00:00"))
    except ValueError:
        try:
            target_time = datetime.datetime.strptime(post_at, "%Y-%m-%d %H:%M:%S")
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid datetime format. Use ISO format (e.g. YYYY-MM-DDTHH:MM:SS).")

    # 1. Create PostingQueue item
    queue_item = PostingQueue(
        content=content,
        channel_id=channel_id,
        status="scheduled"
    )
    db.add(queue_item)
    db.commit()
    db.refresh(queue_item)
    
    # 2. Link in ScheduledPost
    sched = ScheduledPost(
        queue_item_id=queue_item.id,
        content=content,
        channel_id=channel_id,
        post_at=target_time,
        status="scheduled"
    )
    db.add(sched)
    db.commit()
    
    return {"ok": True, "id": sched.id, "scheduled_at": sched.post_at.isoformat()}


# ==========================================
# BACKGROUND WORKER: SCHEDULER & AUTO-POSTER
# ==========================================

async def schedule_worker_loop():
    """
    Checks database for pending scheduled posts and posts them.
    Also handles checking the queue for auto-posting if configured.
    """
    # Create internal async client inside thread
    async_client = httpx.AsyncClient(timeout=30.0)
    print("Background scheduled post worker loop started.")
    
    while True:
        try:
            db = SessionLocal()
            now = datetime.datetime.utcnow()
            
            # Fetch scheduled posts that are due
            due_posts = db.query(ScheduledPost).filter(
                ScheduledPost.status == "scheduled",
                ScheduledPost.post_at <= now
            ).all()
            
            for sched in due_posts:
                print(f"Executing scheduled post ID {sched.id}...")
                queue_item = sched.queue_item
                channel = sched.channel
                
                # Fetch Telegram Bot Token from environment or from active settings passed by UI.
                # Since we operate statelessly, we look up the last logged success token or assume the user has bot token.
                # For safety, let's search if any bot token has been configured. We store it in a temporary text file, 
                # or read from DB. Let's see: we can look up if any posting queue has been approved. 
                # Or, we can save/read the token from the environment variable or a local config.
                # Let's save the bot token in a secure configuration key on database or environment.
                bot_token = os.environ.get("TELEGRAM_BOT_TOKEN")
                
                # If there's no bot_token in environment, let's save the most recently successful token to a local secure data file.
                if not bot_token:
                    token_path = "./data/bot_token.txt"
                    if os.path.exists(token_path):
                        with open(token_path, "r") as f:
                            bot_token = f.read().strip()
                
                if not bot_token or not channel:
                    print(f"Skipping scheduled post {sched.id}: Missing Bot Token or active Channel configuration.")
                    sched.status = "failed"
                    if queue_item:
                        queue_item.status = "failed"
                        queue_item.error_message = "Missing active Bot Token configuration."
                    db.commit()
                    continue
                    
                try:
                    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
                    res = await async_client.post(url, json={"chat_id": channel.chat_id, "text": sched.content})
                    if res.status_code != 200:
                        res_data = res.json()
                        raise Exception(res_data.get("description", "Failed to send message."))
                        
                    sched.status = "posted"
                    if queue_item:
                        queue_item.status = "posted"
                        queue_item.published_at = datetime.datetime.utcnow()
                        queue_item.error_message = None
                    print(f"Scheduled post ID {sched.id} published successfully.")
                except Exception as ex:
                    print(f"Scheduled post ID {sched.id} failed: {ex}")
                    sched.status = "failed"
                    if queue_item:
                        queue_item.status = "failed"
                        queue_item.error_message = str(ex)
                        
                db.commit()
                
            # If Auto-Post enabled: Post approved items immediately
            # If a queue item has status='approved', let's post it in order
            auto_post_token = os.environ.get("TELEGRAM_BOT_TOKEN")
            if not auto_post_token and os.path.exists("./data/bot_token.txt"):
                with open("./data/bot_token.txt", "r") as f:
                    auto_post_token = f.read().strip()
                    
            if auto_post_token:
                approved_item = db.query(PostingQueue).filter(
                    PostingQueue.status == "approved"
                ).order_by(PostingQueue.created_at.asc()).first()
                
                if approved_item and approved_item.channel:
                    print(f"Auto-posting approved queue item ID {approved_item.id}...")
                    
                    # Transactional lock to prevent race conditions during network requests
                    approved_item.status = "posting"
                    db.commit()
                    
                    try:
                        url = f"https://api.telegram.org/bot{auto_post_token}/sendMessage"
                        res = await async_client.post(url, json={
                            "chat_id": approved_item.channel.chat_id, 
                            "text": approved_item.content
                        })
                        if res.status_code != 200:
                            raise Exception(res.json().get("description", "Failed to send message."))
                            
                        approved_item.status = "posted"
                        approved_item.published_at = datetime.datetime.utcnow()
                        approved_item.error_message = None
                        print(f"Approved queue item ID {approved_item.id} auto-posted successfully.")
                    except Exception as ex:
                        print(f"Auto-posting failed: {ex}")
                        approved_item.status = "failed"
                        approved_item.error_message = str(ex)
                    db.commit()
                    
            db.close()
        except Exception as e:
            print(f"Error in scheduler background loop: {e}")
            
        await asyncio.sleep(10) # check every 10 seconds

def start_background_worker():
    def run_worker():
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        loop.run_until_complete(schedule_worker_loop())
        
    thread = threading.Thread(target=run_worker, daemon=True)
    thread.start()

@app.on_event("startup")
def on_startup():
    # Make sure tables exist on launch
    os.makedirs("./data", exist_ok=True)
    from db import Base, engine
    Base.metadata.create_all(bind=engine)
    
    # Start the automated scheduler worker loop in the background
    start_background_worker()


# ==========================================
# FRONTEND ROUTING (SINGLE PAGE APPLICATION)
# ==========================================

# Endpoint to store Telegram Bot Token in local text file on API post so background workers can access it
@app.post("/api/telegram/token")
def save_telegram_token(bot_token: str = Form(...)):
    os.makedirs("./data", exist_ok=True)
    with open("./data/bot_token.txt", "w") as f:
        f.write(bot_token.strip())
    # Also save to environment
    os.environ["TELEGRAM_BOT_TOKEN"] = bot_token.strip()
    return {"ok": True}

# Serve the static app build
# We mount the 'public/' directory at root.
# Make sure public/ exists
os.makedirs("../public", exist_ok=True)

# Mount public folder at /static
app.mount("/static", StaticFiles(directory="../public"), name="static")

@app.get("/")
def serve_home():
    return FileResponse("../public/index.html")

@app.get("/{full_path:path}")
def serve_catch_all(full_path: str):
    # Fallback to SPA index.html for router styling
    html_file = f"../public/{full_path}"
    if os.path.exists(html_file) and os.path.isfile(html_file):
        return FileResponse(html_file)
    return FileResponse("../public/index.html")
