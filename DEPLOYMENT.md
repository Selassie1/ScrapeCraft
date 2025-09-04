# ScrapeCraft Deployment Guide

This guide covers different deployment options for ScrapeCraft.

## 🐳 Single Container Deployment (Recommended)

### Quick Start

```bash
# Clone the repository
git clone <your-repo-url>
cd ScrapeCraft

# Start the application
docker-compose up -d

# Check status
docker-compose ps
```

### Access Points

- **Frontend**: http://localhost:3000
- **API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/health

## 🚀 Production Deployment

### 1. Build and Deploy

```bash
# Build the production image
docker-compose build

# Start in production mode
docker-compose up -d

# Check logs
docker-compose logs -f
```

### 2. Environment Configuration

Create a `.env` file for production:

```bash
# Database
DATABASE_URL=sqlite:///./data/scrapecraft.db

# Redis
REDIS_URL=redis://localhost:6379

# Node Environment
NODE_ENV=production

# Python Path
PYTHONPATH=/app/apps/api:/app/apps/worker
```

### 3. Data Persistence

The application uses Docker volumes for data persistence:

```bash
# View volumes
docker volume ls

# Backup data
docker run --rm -v scrapecraft_scrapecraft_data:/data -v $(pwd):/backup alpine tar czf /backup/scrapecraft-backup.tar.gz -C /data .

# Restore data
docker run --rm -v scrapecraft_scrapecraft_data:/data -v $(pwd):/backup alpine tar xzf /backup/scrapecraft-backup.tar.gz -C /data
```

## ☁️ Cloud Deployment

### AWS EC2

```bash
# Launch EC2 instance (Ubuntu 20.04+)
# Install Docker
sudo apt update
sudo apt install docker.io docker-compose
sudo systemctl start docker
sudo systemctl enable docker

# Clone and run
git clone <your-repo-url>
cd ScrapeCraft
sudo docker-compose up -d
```

### DigitalOcean Droplet

```bash
# Create droplet with Docker pre-installed
# Clone and run
git clone <your-repo-url>
cd ScrapeCraft
docker-compose up -d
```

### Google Cloud Platform

```bash
# Create VM instance
# Install Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sh get-docker.sh

# Clone and run
git clone <your-repo-url>
cd ScrapeCraft
docker-compose up -d
```

## 🔧 Custom Configuration

### Custom Ports

Edit `docker-compose.yml`:

```yaml
services:
  scrapecraft:
    ports:
      - "8080:3000" # Frontend on port 8080
      - "8081:8000" # API on port 8081
      - "6379:6379" # Redis on port 6379
```

### Custom Domain

Use a reverse proxy like Nginx:

```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://localhost:3000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }

    location /api {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

## 📦 Distribution

### Create Distribution Package

```bash
# Build the image
docker build -t scrapecraft:latest .

# Save as tar file
docker save scrapecraft:latest | gzip > scrapecraft-latest.tar.gz

# Distribute the tar file
# On target system:
docker load < scrapecraft-latest.tar.gz
docker run -p 3000:3000 -p 8000:8000 scrapecraft:latest
```

### Docker Hub Distribution

```bash
# Build and tag
docker build -t yourusername/scrapecraft:latest .
docker tag yourusername/scrapecraft:latest yourusername/scrapecraft:v1.0.0

# Push to Docker Hub
docker push yourusername/scrapecraft:latest
docker push yourusername/scrapecraft:v1.0.0

# Users can run:
docker run -p 3000:3000 -p 8000:8000 yourusername/scrapecraft:latest
```

## 🔍 Monitoring and Maintenance

### Health Checks

```bash
# Check application health
curl http://localhost:8000/health

# Check container status
docker-compose ps

# View logs
docker-compose logs -f
```

### Updates

```bash
# Pull latest changes
git pull

# Rebuild and restart
docker-compose down
docker-compose up -d --build
```

### Backup

```bash
# Backup database
docker-compose exec scrapecraft cp /app/data/scrapecraft.db /app/data/backup-$(date +%Y%m%d).db

# Backup volumes
docker run --rm -v scrapecraft_scrapecraft_data:/data -v $(pwd):/backup alpine tar czf /backup/backup-$(date +%Y%m%d).tar.gz -C /data .
```

## 🚨 Troubleshooting

### Common Issues

1. **Port conflicts**: Change ports in `docker-compose.yml`
2. **Permission issues**: Run with `sudo` or add user to docker group
3. **Memory issues**: Increase Docker memory limits
4. **Network issues**: Check firewall settings

### Debug Mode

```bash
# Run with debug logs
docker-compose up

# Access container shell
docker-compose exec scrapecraft bash

# Check Redis
docker-compose exec scrapecraft redis-cli ping
```

### Reset Everything

```bash
# Stop and remove everything
docker-compose down -v
docker system prune -f

# Start fresh
docker-compose up -d --build
```

## 📊 Performance Tuning

### Resource Limits

Edit `docker-compose.yml`:

```yaml
services:
  scrapecraft:
    deploy:
      resources:
        limits:
          memory: 2G
          cpus: "1.0"
        reservations:
          memory: 1G
          cpus: "0.5"
```

### Scaling

For high-traffic deployments:

```bash
# Run multiple instances
docker-compose up -d --scale scrapecraft=3

# Use external Redis
# Edit docker-compose.yml to use external Redis service
```

## 🔒 Security Considerations

### Production Security

1. **Use HTTPS**: Set up SSL certificates
2. **Firewall**: Restrict access to necessary ports
3. **Updates**: Keep Docker and images updated
4. **Backups**: Regular data backups
5. **Monitoring**: Set up monitoring and alerting

### Environment Variables

Never commit sensitive data. Use environment variables:

```bash
# Create .env file
echo "SECRET_KEY=your-secret-key" >> .env
echo "JWT_SECRET=your-jwt-secret" >> .env
```

---

**ScrapeCraft** - Ready for production deployment! 🚀
