# 🚀 Streamlit Data Pipeline Deployment

A production-ready containerized application stack featuring Streamlit, MySQL, and automated data processing with comprehensive security and deployment automation.

## 📋 Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [Features](#features)
- [Prerequisites](#prerequisites)
- [Quick Start](#quick-start)
- [Configuration](#configuration)
- [Services](#services)
- [Security](#security)
- [Deployment](#deployment)
- [Monitoring](#monitoring)
- [Troubleshooting](#troubleshooting)
- [Contributing](#contributing)

## 🔍 Overview

This project provides a complete data pipeline solution with:
- **Streamlit** web application for data visualization and interaction
- **MySQL** database for persistent data storage
- **Scheduler** service for automated data processing and ETL operations
- **Nginx** reverse proxy with SSL/TLS support
- **Docker** containerization for consistent deployment

## 🏗️ Architecture

```
┌─────────────────────────────────────────────┐
│                Internet                     │
└─────────────────┬───────────────────────────┘
                  │ HTTPS (443) / HTTP (80)
┌─────────────────▼───────────────────────────┐
│              Nginx Proxy                    │
│         (SSL Termination)                   │
└─────────────────┬───────────────────────────┘
                  │ HTTP (8501)
┌─────────────────▼───────────────────────────┐
│           Streamlit App                     │
│        (Data Visualization)                 │
└─────────────────┬───────────────────────────┘
                  │
┌─────────────────▼───────────────────────────┐
│             MySQL Database                  │
│         (Persistent Storage)                │
└─────────────────▲───────────────────────────┘
                  │
┌─────────────────▼───────────────────────────┐
│           Scheduler Service                 │
│        (Automated Data Processing)          │
└─────────────────────────────────────────────┘
```

## ✨ Features

### 🔐 Security
- **SSL/TLS encryption** with Let's Encrypt certificates
- **Security headers** (XSS, CSRF, Content-Type protection)
- **Container isolation** with minimal privileges
- **Network segmentation** with Docker networks
- **Resource limits** for all services

### 🚀 Performance
- **Nginx reverse proxy** for optimal performance
- **Connection pooling** and timeout management
- **Health checks** for all services
- **Automatic restarts** on failure
- **Resource optimization** with CPU/memory limits

### 📊 Monitoring
- **Health check endpoints**
- **Comprehensive logging**
- **Container status monitoring**
- **Database connection monitoring**

### 🔄 Automation
- **Automated deployment scripts**
- **Scheduled data processing**
- **Docker Compose orchestration**
- **SSL certificate management**

## 📋 Prerequisites

### System Requirements
- **OS**: Ubuntu 20.04+, Amazon Linux 2, CentOS 7+
- **RAM**: Minimum 2GB, Recommended 4GB+
- **Storage**: Minimum 10GB free space
- **Network**: Internet access for package installation

### Required Software
- Docker Engine 20.10+
- Docker Compose 2.0+
- Nginx 1.18+
- Certbot (for SSL certificates)

## 🚀 Quick Start

### 1. Clone and Setup
```bash
# Clone the repository
git clone <your-repo-url>
cd project_deployment

# Make scripts executable
chmod +x *.sh
```

### 2. Install Dependencies
```bash
# Install Docker and Docker Compose
sudo ./setup-docker.sh

# Install and configure Nginx
sudo ./setup-nginx.sh

# Setup SSL certificates (optional but recommended)
sudo ./setup-ssl.sh
```

### 3. Configure Environment
```bash
# Copy and edit environment variables
cp .env.example .env
nano .env
```

### 4. Deploy Application
```bash
# Start all services
docker compose up -d

# Check status
docker compose ps
```

### 5. Access Application
- **HTTP**: `http://your-domain.com` or `http://your-ip`
- **HTTPS**: `https://your-domain.com` (after SSL setup)
- **Health Check**: `http://your-domain.com/health`

## ⚙️ Configuration

### Environment Variables

Create a `.env` file with the following variables:

```bash
# MySQL Configuration
MYSQL_ROOT_PASSWORD=your_secure_root_password
MYSQL_DATABASE=your_database_name
MYSQL_USER=your_db_user
MYSQL_PASSWORD=your_secure_password

# Container Names
STREAMLIT_CONTAINER_NAME=streamlit_app
SCHEDULER_CONTAINER_NAME=scheduler_service
MYSQL_CONTAINER_NAME=mysql_db

# Application Configuration
DATA_PATH=/data
STREAMLIT_PORT=8501
```

### Nginx Configuration

The project includes two Nginx configurations:
- `nginx-streamlit.conf`: Basic HTTP configuration
- `nginx-streamlit-ssl.conf`: HTTPS configuration with SSL

## 🔧 Services

### 📊 Streamlit Application
- **Purpose**: Web-based data visualization and user interface
- **Port**: 8501 (internal), 80/443 (external via Nginx)
- **Features**: Interactive dashboards, data analysis tools
- **Health Check**: `/_stcore/health`

**Key Files:**
- `services/streamlit/app.py`: Main application
- `services/streamlit/pages/`: Multi-page application structure
- `services/streamlit/utils.py`: Utility functions

### 🗄️ MySQL Database
- **Purpose**: Persistent data storage
- **Port**: 3306 (internal network only)
- **Features**: Automated backups, health monitoring
- **Data**: Stored in Docker volume `mysql_data`

### ⏰ Scheduler Service
- **Purpose**: Automated data processing and ETL operations
- **Features**: Cron-based scheduling, data pipeline automation
- **Configuration**: `services/scheduler/crontab`

**Key Features:**
- Automated data ingestion
- Data transformation and cleaning
- Database updates
- Error handling and logging

## 🔐 Security

### Network Security
- **Internal Communication**: Services communicate via Docker network
- **External Access**: Only Nginx exposed to internet
- **Database Isolation**: MySQL not accessible from outside

### Container Security
- **Minimal Privileges**: `no-new-privileges` flag enabled
- **Capability Dropping**: Only essential capabilities retained
- **Read-Only Mounts**: Application code mounted read-only
- **Resource Limits**: CPU and memory constraints

### SSL/TLS Security
- **Let's Encrypt Certificates**: Free, automated SSL certificates
- **Security Headers**: XSS, CSRF, and content-type protection
- **HTTPS Redirects**: Automatic HTTP to HTTPS redirection

## 🚀 Deployment

### Development Deployment
```bash
# Start services with logs
docker compose up

# Access at http://localhost:8501
```

### Production Deployment
```bash
# Complete production setup
sudo ./setup-docker.sh
sudo ./setup-nginx.sh
sudo ./setup-ssl.sh

# Deploy with production configuration
docker compose up -d

# Monitor logs
docker compose logs -f
```

### AWS EC2 Deployment
1. Launch EC2 instance (t3.medium recommended)
2. Configure security groups (ports 80, 443, 22)
3. Run deployment scripts
4. Configure domain DNS to point to EC2 IP

## 📊 Monitoring

### Health Checks
```bash
# Check all services
docker compose ps

# Check individual service health
curl http://localhost/health

# Check Streamlit health
curl http://localhost:8501/_stcore/health
```

### Logs
```bash
# View all logs
docker compose logs -f

# View specific service logs
docker compose logs -f streamlit
docker compose logs -f mysql
docker compose logs -f scheduler

# Nginx logs
sudo tail -f /var/log/nginx/access.log
sudo tail -f /var/log/nginx/error.log
```

### Resource Usage
```bash
# Monitor container resources
docker stats

# Check disk usage
df -h
docker system df
```

## 🔧 Troubleshooting

### Common Issues

**Service Won't Start**
```bash
# Check logs
docker compose logs service_name

# Restart specific service
docker compose restart service_name

# Rebuild if needed
docker compose up --build service_name
```

**Database Connection Issues**
```bash
# Check MySQL health
docker compose exec mysql mysqladmin ping -u root -p

# Fix MySQL permissions
./fix-mysql.sh
```

**SSL Certificate Issues**
```bash
# Renew certificates
sudo certbot renew

# Test SSL configuration
sudo nginx -t
```

**Performance Issues**
```bash
# Monitor resources
docker stats

# Check available disk space
df -h

# Clean up Docker resources
docker system prune -a
```

### Log Locations
- **Application Logs**: `docker compose logs`
- **Nginx Logs**: `/var/log/nginx/`
- **System Logs**: `/var/log/syslog`

## 🛠️ Useful Commands

### Docker Management
```bash
# Start services
docker compose up -d

# Stop services
docker compose down

# Rebuild and restart
docker compose up --build -d

# View status
docker compose ps

# Scale service
docker compose up -d --scale streamlit=2
```

### Database Management
```bash
# Access MySQL CLI
docker compose exec mysql mysql -u root -p

# Backup database
docker compose exec mysql mysqldump -u root -p database_name > backup.sql

# Restore database
docker compose exec -T mysql mysql -u root -p database_name < backup.sql
```

### Maintenance
```bash
# Update containers
docker compose pull
docker compose up -d

# Clean up unused resources
docker system prune -a

# Check disk usage
docker system df
```

## 📁 Project Structure

```
project_deployment/
├── 📊 services/
│   ├── streamlit/          # Streamlit web application
│   │   ├── app.py         # Main application file
│   │   ├── pages/         # Multi-page application
│   │   ├── utils.py       # Utility functions
│   │   └── Dockerfile.streamlit
│   ├── mysql/             # MySQL database configuration
│   │   └── Dockerfile.mysql
│   └── scheduler/         # Automated data processing
│       ├── script.py      # Main processing script
│       ├── crontab        # Cron configuration
│       └── Dockerfile.scheduler
├── 📈 dataset/            # Data files
├── 🐳 docker-compose.yml  # Container orchestration
├── 🌐 nginx-streamlit.conf    # Nginx HTTP configuration
├── 🔒 nginx-streamlit-ssl.conf # Nginx HTTPS configuration
├── 🚀 setup-docker.sh     # Docker installation script
├── 🌐 setup-nginx.sh      # Nginx setup script
├── 🔒 setup-ssl.sh        # SSL certificate setup
├── 🔧 fix-mysql.sh        # MySQL troubleshooting
└── 📖 README.md           # This file
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature-name`
3. Commit changes: `git commit -am 'Add feature'`
4. Push to branch: `git push origin feature-name`
5. Submit a Pull Request

## 📝 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 📞 Support

For support and questions:
- Create an issue in the GitHub repository
- Check the troubleshooting section above
- Review Docker and Nginx documentation

---

**Made with ❤️ for production-ready deployments**