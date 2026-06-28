# Dockerfile

# Use official Python 3.11 slim image — smaller than full image, has what we need
FROM python:3.11-slim

# Set working directory inside the container
WORKDIR /app

# Copy requirements first — Docker caches this layer separately
# If requirements don't change, Docker reuses the cached layer on rebuild
# This makes rebuilds much faster during development
COPY requirements.txt .

# Install dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of the project
COPY . .

# Create the data directory for ChromaDB persistence
RUN mkdir -p data/chroma_db logs

# Expose the port FastAPI runs on
EXPOSE 8000

# Start the API server
CMD ["python", "api.py"]
