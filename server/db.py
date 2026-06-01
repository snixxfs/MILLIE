import datetime
import json
from sqlalchemy import create_engine, Column, Integer, String, Text, Boolean, ForeignKey, DateTime
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship

DATABASE_URL = "sqlite:///./data/second_brain.db"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class Bookmark(Base):
    __tablename__ = "bookmarks"

    id = Column(Integer, primary_key=True, index=True)
    tweet_id = Column(String(100), unique=True, index=True, nullable=True) # supports X tweet_id or Reddit post id
    tweet_url = Column(String(512), unique=True, index=True, nullable=True)
    author_handle = Column(String(255), nullable=True)
    author_name = Column(String(255), nullable=True)
    tweet_text = Column(Text, nullable=True)
    created_at = Column(String(100), nullable=True) # original post time
    captured_at = Column(DateTime, default=datetime.datetime.utcnow) # sync time
    source_url = Column(String(512), nullable=True) # timeline synced from

class ContentSource(Base):
    __tablename__ = "content_sources"

    id = Column(Integer, primary_key=True, index=True)
    source_type = Column(String(50), index=True) # "instagram", "image", "pdf", "screenshot", "telegram", "manual"
    source_url = Column(String(1024), nullable=True)
    title = Column(String(512), nullable=True)
    extracted_text = Column(Text, nullable=True)
    embedding_json = Column(Text, name="embedding", nullable=True) # serialized float list array
    original_metadata_json = Column(Text, name="original_metadata", nullable=True) # serialized metadata JSON
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    @property
    def embedding(self):
        if self.embedding_json:
            try:
                return json.loads(self.embedding_json)
            except Exception:
                return []
        return []

    @embedding.setter
    def embedding(self, val):
        self.embedding_json = json.dumps(val) if val else None

    @property
    def original_metadata(self):
        if self.original_metadata_json:
            try:
                return json.loads(self.original_metadata_json)
            except Exception:
                return {}
        return {}

    @original_metadata.setter
    def original_metadata(self, val):
        self.original_metadata_json = json.dumps(val) if val else None

class TelegramChannel(Base):
    __tablename__ = "telegram_channels"

    id = Column(Integer, primary_key=True, index=True)
    channel_name = Column(String(255), nullable=False)
    chat_id = Column(String(255), unique=True, index=True, nullable=False) # e.g. @channel_handle or group ID
    channel_type = Column(String(50), default="channel") # "channel" or "group"
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

class PostingQueue(Base):
    __tablename__ = "posting_queue"

    id = Column(Integer, primary_key=True, index=True)
    content = Column(Text, nullable=False)
    media_url = Column(String(1024), nullable=True)
    status = Column(String(50), default="pending_approval") # "pending_approval", "approved", "posted", "failed"
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    published_at = Column(DateTime, nullable=True)
    error_message = Column(Text, nullable=True)
    channel_id = Column(Integer, ForeignKey("telegram_channels.id", ondelete="CASCADE"), nullable=True)

    channel = relationship("TelegramChannel")

class ScheduledPost(Base):
    __tablename__ = "scheduled_posts"

    id = Column(Integer, primary_key=True, index=True)
    queue_item_id = Column(Integer, ForeignKey("posting_queue.id", ondelete="SET NULL"), nullable=True)
    content = Column(Text, nullable=False)
    channel_id = Column(Integer, ForeignKey("telegram_channels.id", ondelete="CASCADE"), nullable=True)
    post_at = Column(DateTime, nullable=False) # target schedule time
    status = Column(String(50), default="scheduled") # "scheduled", "posted", "failed"
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    queue_item = relationship("PostingQueue")
    channel = relationship("TelegramChannel")

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
