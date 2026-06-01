# About the Author: Ayush Kulkarni

### Creator, Lead Developer, & Architect of MILLIE

**Ayush Kulkarni** is an engineer, product designer, and systems builder focused on AI integrations, automation, knowledge graphs, creator productivity tools, and modern SaaS workflows. 

---

## 💡 The Vision Behind MILLIE

As a creator and builder, Ayush realized a common bottleneck: **valuable information is easily collected but quickly forgotten.** We bookmark threads on X, save Reddit guides, take screenshots of landing pages, save academic PDFs, and forward messages in messaging chats. However, this saved knowledge ends up scattered, unindexed, and impossible to leverage when it comes time to create.

Most existing bookmark managers are mere "read later" archives. Ayush built **MILLIE** to bridge the gap between **retrieval** and **creation**. 

MILLIE is designed around three fundamental pillars:
1. **Capture**: Consolidate scattered images, documents, social bookmarks, and notes into a secure local SQLite database.
2. **Understand**: Leverage local OCR pipelines and API-backed semantic vector models to enable conceptual natural language query retrieval.
3. **Publish**: Transform grounded insights immediately into polished, publish-ready assets for Telegram channels and Twitter streams.

---

## 🛠️ Architectural Choices

Ayush designed MILLIE with **simplicity, privacy, and speed** in mind:
- **FastAPI + SQLite**: A lightweight, highly performant stack that can run locally on a developer's machine or self-hosted in a single Docker container.
- **Local OCR (EasyOCR/Tesseract)**: Keeps user privacy secure by extracting text from custom screenshots on the server, avoiding expensive paid SaaS OCR APIs.
- **Stateless Semantic Retrieval**: Uses lightweight NumPy operations for cosine vector calculations in memory, providing fast semantic search without the complexity of external vector databases like Pinecone or Milvus.
- **Thread-safe Queue Scheduler**: A thread daemon posting manager guarantees sequential distribution, eliminating double-post race conditions entirely.

---

## 🌍 Open Source Philosophy

Ayush believes in building in public and equipping developers and creators with robust, fully self-contained tools. MILLIE is released under the **MIT License** to encourage open-source contributions, self-hosted distribution, and community-driven RAG and automation workflows.

### Connect with Ayush Kulkarni:
* **GitHub**: [github.com/ayushkulkarni](https://github.com/ayushkulkarni)
* **LinkedIn**: [linkedin.com/in/ayushkulkarni](https://linkedin.com/in/ayushkulkarni)
* **Twitter**: [@ayushkulkarni](https://twitter.com/ayushkulkarni)
