# Single-stage build for ScrapeCraft
FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    curl \
    nodejs \
    npm \
    && rm -rf /var/lib/apt/lists/*

# Copy package files
COPY package*.json ./
COPY packages/shared/package.json ./packages/shared/
COPY apps/frontend/package.json ./apps/frontend/

# Install Node.js dependencies
RUN npm ci --only=production

# Copy source code
COPY packages/shared ./packages/shared
COPY apps/frontend ./apps/frontend

# Build frontend
WORKDIR /app/apps/frontend
ENV NEXT_TELEMETRY_DISABLED=1
RUN npm run build

# Go back to root
WORKDIR /app

# Copy Python requirements
COPY apps/api/requirements.txt ./apps/api/
COPY apps/worker/requirements.txt ./apps/worker/

# Install Python dependencies
RUN pip install --no-cache-dir -r apps/api/requirements.txt
RUN pip install --no-cache-dir -r apps/worker/requirements.txt

# Install Playwright browsers
RUN playwright install chromium
RUN playwright install-deps chromium

# Copy application code
COPY apps/api ./apps/api
COPY apps/worker ./apps/worker

# Copy startup script
COPY start.sh /app/start.sh
RUN chmod +x /app/start.sh

# Create data directory
RUN mkdir -p /app/data

# Install Redis
RUN apt-get update && apt-get install -y redis-server && rm -rf /var/lib/apt/lists/*

# Expose ports
EXPOSE 3000 8000 6379

# Set environment variables
ENV NODE_ENV=production
ENV PYTHONPATH=/app/apps/api:/app/apps/worker
ENV DATABASE_URL=sqlite:///./data/scrapecraft.db
ENV REDIS_URL=redis://localhost:6379

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
  CMD curl -f http://localhost:8000/health || exit 1

# Start the application
CMD ["/app/start.sh"]