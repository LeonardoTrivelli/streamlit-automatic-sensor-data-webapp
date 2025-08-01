#!/bin/bash

echo "🔄 Fixing MySQL connection issues..."
echo "=================================="

# Stop all containers
echo "1. Stopping containers..."
sudo docker compose down

# Remove MySQL volume to force re-initialization
echo "2. Removing MySQL volume to force re-initialization..."
sudo docker volume rm project_mysql_data 2>/dev/null || echo "Volume doesn't exist or already removed"

# Rebuild containers without cache
echo "3. Rebuilding containers..."
sudo docker compose build --no-cache

# Start containers
echo "4. Starting containers..."
sudo docker compose up -d

echo ""
echo "✅ Fix applied! Monitoring logs..."
echo "=================================="

# Show logs
sudo docker compose logs -f --tail=50
