# ScrapeCraft

**An intelligent email scraper with web crawling capabilities**

ScrapeCraft is a powerful email extraction tool that combines static parsing with dynamic rendering to discover contact information from websites. Built with a modern monorepo architecture featuring Next.js frontend, FastAPI backend, and intelligent crawling workers.

## 🏗️ Project Structure

```
ScrapeCraft/
├── apps/
│   ├── api/                 # FastAPI backend
│   ├── worker/              # Arq worker for crawling
│   └── frontend/            # Next.js 14 frontend
├── packages/
│   └── shared/              # Shared types and utilities
├── docker-compose.yml       # Production Docker setup
├── Dockerfile              # Single container build
├── package.json            # Root package configuration
└── README.md              # This file
```

## 🚀 Quick Start

### Option 1: Development Setup (Recommended for Development)

### Prerequisites

- **Node.js** 18+ and **npm** 9+
- **Python** 3.11+
- **Docker** (for Redis)

### 1. Clone and Setup

```bash
# Clone the repository
git clone <your-repo-url>
cd ScrapeCraft

# Run the setup script
# On Windows:
dev-setup.bat

# On Linux/Mac:
chmod +x dev-setup.sh
./dev-setup.sh
```

### 2. Start Services

```bash
# Start Redis
docker run -d -p 6379:6379 redis:7-alpine

# Start all services
npm run dev

# Or start individually:
# API: cd apps/api && python main.py
# Worker: cd apps/worker && python run_worker.py
# Frontend: cd apps/frontend && npm run dev
```

### 3. Access the Application

- **Frontend**: http://localhost:3000
- **API Docs**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/health

### Option 2: Docker Setup (For Production)

### Prerequisites

- **Docker** and **Docker Compose**
- **Git**

### 1. Clone and Run

```bash
# Clone the repository
git clone <your-repo-url>
cd ScrapeCraft

# Start with simple Docker setup
docker-compose -f docker-compose.simple.yml up -d

# Check if everything is running
docker-compose -f docker-compose.simple.yml ps
```

### 2. Access the Application

- **Frontend**: http://localhost:3000
- **API Docs**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/health

### 3. Stop the Application

```bash
# Stop all services
docker-compose -f docker-compose.simple.yml down

# Stop and remove volumes (clears data)
docker-compose -f docker-compose.simple.yml down -v
```

## 🐳 Docker Commands

### Production Deployment

```bash
# Build and start the application
docker-compose up -d --build

# View logs
docker-compose logs -f

# Restart the application
docker-compose restart

# Update the application
docker-compose pull
docker-compose up -d --build
```

### Development with Docker

```bash
# Build the image
docker build -t scrapecraft .

# Run the container
docker run -p 3000:3000 -p 8000:8000 -p 6379:6379 scrapecraft

# Run with volume for data persistence
docker run -p 3000:3000 -p 8000:8000 -p 6379:6379 -v scrapecraft_data:/app/data scrapecraft
```

## 🛠️ Development Setup (Without Docker)

### Prerequisites

- **Node.js** 18+ and **npm** 9+
- **Python** 3.11+
- **Redis** (install locally or use Docker)

### 1. Clone and Setup

```bash
git clone <your-repo-url>
cd ScrapeCraft

# Install root dependencies
npm install

# Install shared package dependencies
cd packages/shared
npm install
npm run build
cd ../..

# Install frontend dependencies
cd apps/frontend
npm install
cd ../..

# Install API dependencies
cd apps/api
pip install -r requirements.txt
cd ../..

# Install worker dependencies
cd apps/worker
pip install -r requirements.txt
cd ../..
```

### 2. Environment Configuration

```bash
# Copy environment template
cp env.example .env

# Edit .env with your configuration
# Key variables to set:
# - DATABASE_URL=sqlite:///./data/scrapecraft.db
# - REDIS_URL=redis://localhost:6379
```

### 3. Start Development Environment

```bash
# Start Redis (if not using Docker)
docker run -d -p 6379:6379 redis:7-alpine

# Start all services
npm run dev

# Or start services individually
npm run dev:frontend    # Frontend on http://localhost:3000
npm run dev:api         # API on http://localhost:8000
npm run dev:worker      # Worker process
```

## 🏗️ Architecture

### System Components

1. **Frontend (Next.js 14)**
   - React with TypeScript
   - shadcn/ui components
   - Tailwind CSS styling
   - Dark mode support
   - Real-time job updates

2. **API (FastAPI)**
   - Python 3.11+
   - SQLite database
   - RESTful endpoints
   - Job management
   - Data export (CSV/JSON)

3. **Worker (Arq)**
   - Redis-based task queue
   - Playwright for dynamic rendering
   - httpx + selectolax for static parsing
   - Intelligent crawling strategies

4. **Shared Package**
   - TypeScript types and schemas
   - Zod validation schemas
   - Utility functions

### Data Flow

```
User Input → Frontend → API → Job Queue → Worker → Database → Results
                ↓
            Real-time Updates (SSE)
```

## 🔧 Configuration

### Environment Variables

| Variable       | Description                | Default                           |
| -------------- | -------------------------- | --------------------------------- |
| `REDIS_URL`    | Redis connection string    | `redis://localhost:6379`          |
| `DATABASE_URL` | Database connection string | `sqlite:///./data/scrapecraft.db` |
| `NODE_ENV`     | Node environment           | `production`                      |
| `PYTHONPATH`   | Python path                | `/app/apps/api:/app/apps/worker`  |

### Database Schema

- **jobs**: Crawling job metadata and status
- **rows**: Extracted data rows with JSON blob
- **artifacts**: Generated files (CSV, JSON, etc.)

## 📚 API Documentation

### Core Endpoints

- `POST /api/v1/jobs` - Create crawling job
- `GET /api/v1/jobs/{id}` - Get job status
- `GET /api/v1/jobs/{id}/events` - Stream job events (SSE)
- `GET /api/v1/extraction/{id}/rows` - Get extracted data
- `GET /api/v1/extraction/{id}/export` - Export data to CSV/JSON
- `GET /health` - Health check

### Example Usage

```bash
# Create a job
curl -X POST "http://localhost:8000/api/v1/jobs" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://example.com",
    "max_pages": 100,
    "respect_robots": true
  }'

# Check job status
curl "http://localhost:8000/api/v1/jobs/{job_id}"

# Export data
curl "http://localhost:8000/api/v1/extraction/{job_id}/export?format=csv" \
  -o results.csv
```

## 🚀 Production Deployment

### Single Container Deployment

The application is designed to run in a single Docker container with all services:

- **Frontend**: Next.js production build
- **API**: FastAPI with Uvicorn
- **Worker**: Arq worker process
- **Redis**: Embedded Redis server

### Deployment Options

1. **Self-hosted**: Use the provided Docker setup
2. **Cloud Platforms**: Deploy to any Docker-compatible platform
3. **Kubernetes**: Use the Docker image in K8s deployments

### Scaling

For high-traffic deployments, consider:

- Separate Redis instance
- Multiple worker containers
- Load balancer for API
- CDN for frontend assets

## 🧪 Testing

### Docker Testing

```bash
# Test the full system
docker-compose up -d
curl http://localhost:8000/health

# Test frontend
curl http://localhost:3000

# Test API
curl http://localhost:8000/docs
```

### Development Testing

```bash
# Frontend tests
cd apps/frontend
npm run test

# API tests
cd apps/api
pytest

# Integration tests
npm run test:integration
```

## 📦 Packaging for Distribution

### Create a Release

```bash
# Build the production image
docker build -t scrapecraft:latest .

# Tag for version
docker tag scrapecraft:latest scrapecraft:v1.0.0

# Save as tar file for distribution
docker save scrapecraft:latest | gzip > scrapecraft-latest.tar.gz

# Load on target system
docker load < scrapecraft-latest.tar.gz
```

### Docker Hub Distribution

```bash
# Build and push to Docker Hub
docker build -t yourusername/scrapecraft:latest .
docker push yourusername/scrapecraft:latest

# Users can then run:
docker run -p 3000:3000 -p 8000:8000 yourusername/scrapecraft:latest
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

### Development Guidelines

- Follow TypeScript/ESLint rules
- Use Python type hints
- Write comprehensive tests
- Update documentation
- Follow conventional commits

## 📄 License

[Add your license here]

## 🆘 Support

- **Issues**: Create GitHub issues for bugs/features
- **Documentation**: Check this README
- **Discussions**: Use GitHub Discussions for questions

---

**ScrapeCraft** - Intelligent web scraping for contact discovery

Built with ❤️ using Next.js, FastAPI, and Playwright
