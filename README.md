# Dialogue Manager - Docker Deployment

## 📁 Project Structure
```
dialogue-manager/
├── main.py              # FastAPI backend
├── index.html           # Frontend UI
├── requirements.txt     # Python dependencies
├── Dockerfile          # Docker image definition
├── docker-compose.yml  # Multi-container setup
├── nginx.conf          # Nginx configuration
├── deploy.sh           # Deployment script
├── data/               # SQLite database storage
└── README.md           # This file
```

## 🚀 Quick Deploy

### Method 1: Using deploy script
```bash
# Make script executable
chmod +x deploy.sh

# Run deployment
./deploy.sh
```

### Method 2: Manual deployment
```bash
# Create data directory
mkdir -p data

# Build and run with Docker Compose
docker-compose up --build -d

# Check status
docker-compose ps
```

## 🌐 Access URLs

- **Main Application**: http://localhost
- **API Documentation**: http://localhost/api/docs
- **Health Check**: http://localhost/health

## 🛠️ Development

### Local development without Docker
```bash
# Install dependencies
pip install -r requirements.txt

# Run API server
python main.py

# Open index.html in browser
# Update apiBase to 'http://localhost:8000' in index.html
```

### View logs
```bash
# All services
docker-compose logs

# Specific service
docker-compose logs dialogue-manager
docker-compose logs nginx
```

### Stop services
```bash
docker-compose down
```

## 🗄️ Database

- SQLite database stored in `./data/dialogue.db`
- Automatically initialized with English scenarios
- Persists between container restarts

## 🏗️ Architecture

```
Internet → Nginx (Port 80) → FastAPI (Port 8000)
                ↓
            Static Files (index.html)
                ↓
            SQLite Database
```

## 📊 Monitoring

### Health checks
- Container health: `docker-compose ps`
- API health: `curl http://localhost/health`
- Nginx status: `curl -I http://localhost`

### Performance monitoring
```bash
# Resource usage
docker stats

# Container logs with timestamps
docker-compose logs -t --tail=50
```

## 🔧 Configuration

### Environment Variables
```bash
# Database path (optional)
DATABASE_PATH=/app/data/dialogue.db
```

### Nginx Features
- Gzip compression enabled
- Rate limiting (10 req/s)
- Security headers
- CORS support
- Static file serving

### Docker Features
- Multi-stage optimized build
- Non-root user execution
- Health checks
- Volume persistence
- Automatic restart policy

## 🚨 Troubleshooting

### Port already in use
```bash
# Check what's using port 80
sudo netstat -tulpn | grep :80

# Use different port
# Edit docker-compose.yml: "8080:80"
```

### Database issues
```bash
# Check database file
ls -la data/

# Reset database
rm -f data/dialogue.db
docker-compose restart dialogue-manager
```

### Container won't start
```bash
# Check logs
docker-compose logs dialogue-manager

# Rebuild without cache
docker-compose build --no-cache
```

## 📈 Production Tips

1. **Use HTTPS**: Add SSL certificate to nginx
2. **Environment-specific configs**: Use .env files
3. **Backup database**: Regular backup of `data/` folder
4. **Monitor resources**: Set up monitoring (Prometheus/Grafana)
5. **Scale horizontally**: Add more dialogue-manager replicas

## 🛡️ Security

- Non-root container execution
- Security headers in nginx
- Rate limiting enabled
- No sensitive data in images
- Database stored in mounted volume