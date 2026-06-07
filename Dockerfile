FROM python:3.11-slim

WORKDIR /app

# Install system dependencies for OpenCV and TensorFlow
RUN apt-get update && apt-get install -y \
    libsm6 \
    libxext6 \
    libxrender-dev \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Set environment variables
ENV PYTHONUNBUFFERED=1
ENV FLASK_APP=services/api/server.py
ENV FLASK_ENV=production

# Expose port
EXPOSE 5000

# Health check endpoint (use PORT env var, default to 5000)
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD python -c "import urllib.request, os; port=os.environ.get('PORT', '5000'); urllib.request.urlopen(f'http://localhost:{port}/api/health').read()"

# Run Flask server on all interfaces (use PORT env var from Render)
CMD sh -c "flask run --host=0.0.0.0 --port=${PORT:-5000}"
