# Kronix LIMS - Deployment Guide

This guide covers deployment configurations for different environments.

## 🚀 Quick Deployment Options

### Option 1: Development Environment (Recommended for Evaluation)

**Best for**: Testing, evaluation, development

```bash
# Clone and start
git clone https://github.com/Kronix/kronix.git
cd Kronix
docker-compose -f docker-compose.dev.yml up -d

# Initialize
docker-compose -f docker-compose.dev.yml exec web python manage.py migrate
docker-compose -f docker-compose.dev.yml exec web python manage.py createsuperuser
docker-compose -f docker-compose.dev.yml exec web python /home/Kronix/scripts/sample_data.py

# Access at http://localhost:8000
```

### Option 2: Production Environment

**Best for**: Live deployment, production use

```bash
# Clone and configure
git clone https://github.com/Kronix/kronix.git
cd Kronix
cp docker-compose.dev.yml docker-compose.prod.yml

# Edit production configuration (see Production Setup section)
# Start production services
docker-compose -f docker-compose.prod.yml up -d
```

### Option 3: Cloud Deployment

**Best for**: Scalable, managed deployment

- **DigitalOcean**: Use the one-click deployment button
- **AWS/Azure/GCP**: Deploy using container services
- **Heroku**: Use the provided Procfile

## 🔧 Development Environment

### System Requirements

**Minimum Requirements**:

- **CPU**: 2 cores
- **RAM**: 4GB
- **Storage**: 10GB free space
- **OS**: Linux, macOS, or Windows with WSL2

**Recommended Requirements**:

- **CPU**: 4+ cores
- **RAM**: 8GB+
- **Storage**: 20GB+ SSD
- **OS**: Linux (Ubuntu 20.04+)

### Docker Compose Configuration

**File**: `docker-compose.dev.yml`

```yaml
version: "3.8"

services:
  # PostgreSQL Database
  db:
    image: postgres:13
    container_name: kronix-dev-db
    environment:
      POSTGRES_DB: kronix
      POSTGRES_USER: pguser
      POSTGRES_PASSWORD: pgpassword
    volumes:
      - KRONIX_dev_data:/var/lib/postgresql/data
    ports:
      - "5432:5432"
    restart: unless-stopped

  # Redis Cache
  redis:
    image: redis:7-alpine
    container_name: kronix-dev-redis
    restart: unless-stopped

  # Kronix Web Application
  web:
    build: .
    container_name: kronix-dev-web
    environment:
      KRONIX_DEBUG: "True"
      KRONIX_DB_ENGINE: postgresql
      KRONIX_DB_NAME: kronix
      KRONIX_DB_USER: pguser
      KRONIX_DB_PASSWORD: pgpassword
      KRONIX_DB_HOST: db
      KRONIX_DB_PORT: 5432
      KRONIX_CACHE_HOST: redis
      KRONIX_CACHE_PORT: 6379
      KRONIX_SECRET_KEY: dev-secret-key-change-in-production
      KRONIX_PLUGINS_ENABLED: "True"
      KRONIX_AUTO_UPDATE: "True"
    volumes:
      - KRONIX_dev_media:/home/Kronix/data/media
      - KRONIX_dev_static:/home/Kronix/data/static
      - ./scripts:/home/Kronix/scripts
    ports:
      - "8000:8000"
    depends_on:
      - db
      - redis
    restart: unless-stopped

  # Background Worker
  worker:
    build: .
    container_name: kronix-dev-worker
    command: invoke worker
    environment:
      KRONIX_DEBUG: "True"
      KRONIX_DB_ENGINE: postgresql
      KRONIX_DB_NAME: kronix
      KRONIX_DB_USER: pguser
      KRONIX_DB_PASSWORD: pgpassword
      KRONIX_DB_HOST: db
      KRONIX_DB_PORT: 5432
      KRONIX_CACHE_HOST: redis
      KRONIX_CACHE_PORT: 6379
      KRONIX_SECRET_KEY: dev-secret-key-change-in-production
    volumes:
      - KRONIX_dev_media:/home/Kronix/data/media
    depends_on:
      - db
      - redis
    restart: unless-stopped

volumes:
  KRONIX_dev_data:
  KRONIX_dev_media:
  KRONIX_dev_static:
```

### Environment Variables

**Development Environment Variables**:

| Variable                    | Value            | Description          |
| --------------------------- | ---------------- | -------------------- |
| `KRONIX_DEBUG`           | `True`           | Enable debug mode    |
| `KRONIX_DB_ENGINE`       | `postgresql`     | Database engine      |
| `KRONIX_DB_NAME`         | `kronix`      | Database name        |
| `KRONIX_DB_USER`         | `pguser`         | Database user        |
| `KRONIX_DB_PASSWORD`     | `pgpassword`     | Database password    |
| `KRONIX_DB_HOST`         | `db`             | Database host        |
| `KRONIX_DB_PORT`         | `5432`           | Database port        |
| `KRONIX_CACHE_HOST`      | `redis`          | Redis cache host     |
| `KRONIX_CACHE_PORT`      | `6379`           | Redis cache port     |
| `KRONIX_SECRET_KEY`      | `dev-secret-key` | Django secret key    |
| `KRONIX_PLUGINS_ENABLED` | `True`           | Enable plugin system |
| `KRONIX_AUTO_UPDATE`     | `True`           | Auto-run migrations  |

## 🏭 Production Environment

### Production Configuration

**File**: `docker-compose.prod.yml`

```yaml
version: "3.8"

services:
  # PostgreSQL Database with persistent storage
  db:
    image: postgres:13
    container_name: kronix-prod-db
    environment:
      POSTGRES_DB: kronix
      POSTGRES_USER: ${DB_USER}
      POSTGRES_PASSWORD: ${DB_PASSWORD}
    volumes:
      - /opt/Kronix/data/postgres:/var/lib/postgresql/data
      - /opt/Kronix/backups:/backups
    restart: always
    logging:
      driver: "json-file"
      options:
        max-size: "10m"
        max-file: "3"

  # Redis Cache
  redis:
    image: redis:7-alpine
    container_name: kronix-prod-redis
    command: redis-server --appendonly yes
    volumes:
      - /opt/Kronix/data/redis:/data
    restart: always

  # Kronix Web Application
  web:
    image: Kronix/kronix:latest
    container_name: kronix-prod-web
    environment:
      KRONIX_DEBUG: "False"
      KRONIX_DB_ENGINE: postgresql
      KRONIX_DB_NAME: kronix
      KRONIX_DB_USER: ${DB_USER}
      KRONIX_DB_PASSWORD: ${DB_PASSWORD}
      KRONIX_DB_HOST: db
      KRONIX_DB_PORT: 5432
      KRONIX_CACHE_HOST: redis
      KRONIX_CACHE_PORT: 6379
      KRONIX_SECRET_KEY: ${SECRET_KEY}
      KRONIX_ALLOWED_HOSTS: ${ALLOWED_HOSTS}
      KRONIX_PLUGINS_ENABLED: "True"
      KRONIX_EMAIL_HOST: ${EMAIL_HOST}
      KRONIX_EMAIL_PORT: ${EMAIL_PORT}
      KRONIX_EMAIL_USERNAME: ${EMAIL_USERNAME}
      KRONIX_EMAIL_PASSWORD: ${EMAIL_PASSWORD}
      KRONIX_EMAIL_USE_TLS: "True"
    volumes:
      - /opt/Kronix/data/media:/home/Kronix/data/media
      - /opt/Kronix/data/static:/home/Kronix/data/static
      - /opt/Kronix/logs:/home/Kronix/logs
    ports:
      - "80:8000"
    depends_on:
      - db
      - redis
    restart: always
    logging:
      driver: "json-file"
      options:
        max-size: "10m"
        max-file: "5"

  # Background Worker
  worker:
    image: Kronix/kronix:latest
    container_name: kronix-prod-worker
    command: invoke worker
    environment:
      KRONIX_DEBUG: "False"
      KRONIX_DB_ENGINE: postgresql
      KRONIX_DB_NAME: kronix
      KRONIX_DB_USER: ${DB_USER}
      KRONIX_DB_PASSWORD: ${DB_PASSWORD}
      KRONIX_DB_HOST: db
      KRONIX_DB_PORT: 5432
      KRONIX_CACHE_HOST: redis
      KRONIX_CACHE_PORT: 6379
      KRONIX_SECRET_KEY: ${SECRET_KEY}
    volumes:
      - /opt/Kronix/data/media:/home/Kronix/data/media
      - /opt/Kronix/logs:/home/Kronix/logs
    depends_on:
      - db
      - redis
    restart: always

  # Nginx Reverse Proxy (optional)
  nginx:
    image: nginx:alpine
    container_name: kronix-prod-nginx
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf:ro
      - /opt/Kronix/ssl:/etc/nginx/ssl:ro
      - /opt/Kronix/data/static:/static:ro
    ports:
      - "443:443"
      - "80:80"
    depends_on:
      - web
    restart: always
```

### Production Environment Variables

**File**: `.env`

```bash
# Database Configuration
DB_USER=KRONIX_user
DB_PASSWORD=secure_database_password_here

# Django Configuration
SECRET_KEY=your-very-long-secret-key-here-change-this
ALLOWED_HOSTS=yourdomain.com,www.yourdomain.com,localhost

# Email Configuration (for notifications)
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USERNAME=your-email@gmail.com
EMAIL_PASSWORD=your-app-password

# SSL Configuration
SSL_CERT_PATH=/opt/Kronix/ssl/cert.pem
SSL_KEY_PATH=/opt/Kronix/ssl/key.pem
```

### SSL/TLS Configuration

**Nginx Configuration** (`nginx.conf`):

```nginx
events {
    worker_connections 1024;
}

http {
    upstream kronix {
        server web:8000;
    }

    # Redirect HTTP to HTTPS
    server {
        listen 80;
        server_name yourdomain.com www.yourdomain.com;
        return 301 https://$server_name$request_uri;
    }

    # HTTPS Server
    server {
        listen 443 ssl http2;
        server_name yourdomain.com www.yourdomain.com;

        ssl_certificate /etc/nginx/ssl/cert.pem;
        ssl_certificate_key /etc/nginx/ssl/key.pem;
        ssl_protocols TLSv1.2 TLSv1.3;
        ssl_ciphers HIGH:!aNULL:!MD5;

        # Static files
        location /static/ {
            alias /static/;
            expires 30d;
            add_header Cache-Control "public, immutable";
        }

        # Proxy to Kronix
        location / {
            proxy_pass http://kronix;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
            proxy_set_header X-Forwarded-Proto $scheme;
        }
    }
}
```

## ☁️ Cloud Deployment

### DigitalOcean Deployment

**One-Click Deployment**:

1. Click the "Deploy to DigitalOcean" button
2. Configure droplet size (minimum: 2GB RAM)
3. Set environment variables
4. Deploy and access via provided IP

**Manual Deployment**:

```bash
# Create droplet
doctl compute droplet create kronix-prod \
  --image ubuntu-20-04-x64 \
  --size s-2vcpu-4gb \
  --region nyc1

# SSH and install Docker
ssh root@droplet-ip
curl -fsSL https://get.docker.com -o get-docker.sh
sh get-docker.sh

# Deploy application
git clone https://github.com/Kronix/kronix.git
cd Kronix
docker-compose -f docker-compose.prod.yml up -d
```

### AWS Deployment

**Using ECS (Elastic Container Service)**:

1. **Create ECS Cluster**:

   ```bash
   aws ecs create-cluster --cluster-name kronix-cluster
   ```

2. **Create Task Definition**:

   ```json
   {
     "family": "kronix-task",
     "networkMode": "awsvpc",
     "requiresCompatibilities": ["FARGATE"],
     "cpu": "1024",
     "memory": "2048",
     "containerDefinitions": [
       {
         "name": "kronix-web",
         "image": "Kronix/kronix:latest",
         "portMappings": [
           {
             "containerPort": 8000,
             "protocol": "tcp"
           }
         ],
         "environment": [
           {
             "name": "KRONIX_DEBUG",
             "value": "False"
           }
         ]
       }
     ]
   }
   ```

3. **Create Service**:
   ```bash
   aws ecs create-service \
     --cluster kronix-cluster \
     --service-name kronix-service \
     --task-definition kronix-task \
     --desired-count 1 \
     --launch-type FARGATE
   ```

### Heroku Deployment

**Using Heroku CLI**:

```bash
# Login and create app
heroku login
heroku create your-kronix-app

# Set environment variables
heroku config:set KRONIX_DEBUG=False
heroku config:set KRONIX_SECRET_KEY=your-secret-key
heroku config:set KRONIX_DB_ENGINE=postgresql

# Add PostgreSQL addon
heroku addons:create heroku-postgresql:hobby-dev

# Deploy
git push heroku main

# Run migrations
heroku run python manage.py migrate
heroku run python manage.py createsuperuser
```

## 🔒 Security Configuration

### Production Security Checklist

**Essential Security Settings**:

- [ ] Change default passwords
- [ ] Set strong `SECRET_KEY`
- [ ] Enable HTTPS/SSL
- [ ] Configure firewall rules
- [ ] Set up regular backups
- [ ] Enable logging and monitoring
- [ ] Update allowed hosts
- [ ] Configure CORS settings
- [ ] Set up rate limiting
- [ ] Enable security headers

**Environment Variables for Security**:

```bash
# Security
KRONIX_DEBUG=False
KRONIX_SECRET_KEY=your-very-long-random-secret-key
KRONIX_ALLOWED_HOSTS=yourdomain.com,www.yourdomain.com

# Database Security
KRONIX_DB_PASSWORD=strong-database-password
KRONIX_DB_SSLMODE=require

# Session Security
KRONIX_SESSION_COOKIE_SECURE=True
KRONIX_CSRF_COOKIE_SECURE=True
KRONIX_SECURE_SSL_REDIRECT=True
```

### Firewall Configuration

**UFW (Ubuntu Firewall)**:

```bash
# Enable firewall
ufw enable

# Allow SSH
ufw allow ssh

# Allow HTTP/HTTPS
ufw allow 80/tcp
ufw allow 443/tcp

# Allow database (only from application server)
ufw allow from 10.0.0.0/8 to any port 5432
```

## 📊 Monitoring and Logging

### Application Monitoring

**Docker Logs**:

```bash
# View all service logs
docker-compose -f docker-compose.prod.yml logs -f

# View specific service
docker-compose -f docker-compose.prod.yml logs -f web

# View last 100 lines
docker-compose -f docker-compose.prod.yml logs --tail=100 web
```

**Log Rotation Configuration**:

```yaml
logging:
  driver: "json-file"
  options:
    max-size: "10m"
    max-file: "5"
```

### Health Checks

**Docker Health Checks**:

```yaml
web:
  healthcheck:
    test: ["CMD", "curl", "-f", "http://localhost:8000/api/"]
    interval: 30s
    timeout: 10s
    retries: 3
    start_period: 40s
```

**External Monitoring**:

- **Uptime Robot**: Monitor application availability
- **New Relic**: Application performance monitoring
- **DataDog**: Infrastructure and application monitoring
- **Prometheus + Grafana**: Custom metrics and dashboards

## 💾 Backup and Recovery

### Database Backup

**Automated Backup Script**:

```bash
#!/bin/bash
# backup.sh

DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_DIR="/opt/Kronix/backups"
DB_CONTAINER="kronix-prod-db"

# Create backup
docker exec $DB_CONTAINER pg_dump -U KRONIX_user kronix > $BACKUP_DIR/backup_$DATE.sql

# Compress backup
gzip $BACKUP_DIR/backup_$DATE.sql

# Remove backups older than 30 days
find $BACKUP_DIR -name "backup_*.sql.gz" -mtime +30 -delete

echo "Backup completed: backup_$DATE.sql.gz"
```

**Cron Job for Daily Backups**:

```bash
# Add to crontab
0 2 * * * /opt/Kronix/scripts/backup.sh >> /var/log/kronix-backup.log 2>&1
```

### Recovery Procedures

**Restore from Backup**:

```bash
# Stop services
docker-compose -f docker-compose.prod.yml down

# Restore database
gunzip -c /opt/Kronix/backups/backup_20240215_020000.sql.gz | \
docker exec -i kronix-prod-db psql -U KRONIX_user kronix

# Start services
docker-compose -f docker-compose.prod.yml up -d
```

## 🔧 Maintenance

### Regular Maintenance Tasks

**Weekly Tasks**:

- Review application logs
- Check disk space usage
- Verify backup integrity
- Update security patches

**Monthly Tasks**:

- Update Docker images
- Review user accounts
- Analyze performance metrics
- Test disaster recovery procedures

**Maintenance Commands**:

```bash
# Update Docker images
docker-compose -f docker-compose.prod.yml pull
docker-compose -f docker-compose.prod.yml up -d

# Clean up unused Docker resources
docker system prune -f

# Check disk usage
df -h
du -sh /opt/Kronix/data/*

# View system resources
docker stats
```

## 🚨 Troubleshooting

### Common Deployment Issues

**Port Conflicts**:

```bash
# Check port usage
netstat -tulpn | grep :8000

# Change port in docker-compose.yml
ports:
  - "8001:8000"  # Use different external port
```

**Database Connection Issues**:

```bash
# Check database container
docker-compose -f docker-compose.prod.yml logs db

# Test database connection
docker-compose -f docker-compose.prod.yml exec web python manage.py dbshell
```

**Memory Issues**:

```bash
# Check memory usage
free -h
docker stats

# Increase swap space
sudo fallocate -l 2G /swapfile
sudo chmod 600 /swapfile
sudo mkswap /swapfile
sudo swapon /swapfile
```

### Performance Optimization

**Database Optimization**:

```sql
-- Check database size
SELECT pg_size_pretty(pg_database_size('kronix'));

-- Analyze query performance
EXPLAIN ANALYZE SELECT * FROM part_part WHERE critical_low_threshold < 50;

-- Update statistics
ANALYZE;
```

**Application Optimization**:

```bash
# Enable production optimizations
export KRONIX_DEBUG=False
export KRONIX_CACHE_TIMEOUT=3600

# Collect static files
docker-compose exec web python manage.py collectstatic --noinput
```

---

_This deployment guide covers various deployment scenarios. Choose the option that best fits your requirements and infrastructure. For production deployments, always follow security best practices and maintain regular backups._
