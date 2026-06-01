FROM python:3.10-slim

# Install system dependencies for OpenCV (EasyOCR) and Tesseract OCR
RUN apt-get update && apt-get install -y \
    tesseract-ocr \
    libgl1-mesa-glx \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

# Set working directory inside container
WORKDIR /app

# Copy python dependencies list
COPY server/requirements.txt .

# Install python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Pre-download English models for EasyOCR to prevent first-run request timeouts
RUN python -c "import easyocr; reader = easyocr.Reader(['en'], gpu=False)"

# Copy backend and frontend source files
COPY server/ ./server/
COPY public/ ./public/

# Create folders for uploads and SQLite database storage
RUN mkdir -p ./server/data/uploads

# Expose FastAPI application port
EXPOSE 8000

# Set environment variables
ENV PYTHONUNBUFFERED=1

# Command to execute
CMD ["sh", "-c", "cd server && uvicorn app:app --host 0.0.0.0 --port 8000"]
