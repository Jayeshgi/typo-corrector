# Use the official Python image
FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
# Store HuggingFace cache in a predictable location
ENV HF_HOME=/app/.cache/huggingface
ENV BACKEND_PORT=8000

# Install system dependencies (build-essential needed for some python packages like pyspellchecker if pre-built wheels are missing)
RUN apt-get update && apt-get install -y \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
# Using CPU-only PyTorch to keep the image size manageable for production.
# If GPU support is needed, remove the --extra-index-url flag.
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    --extra-index-url https://download.pytorch.org/whl/cpu

# Copy the backend code
COPY backend/ ./backend/

# Download the BERT model weights during the build phase so they are cached in the image.
# This prevents the app from downloading the model every time the container starts.
RUN python -c "from backend.utils.bert_loader import load_model; load_model()"

# Expose the application port
EXPOSE 8000

# Command to run the application
CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
