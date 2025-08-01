#!/bin/bash
# Script di installazione completo per Nginx + Streamlit su EC2

set -e

echo "🚀 Installazione Nginx + Streamlit Setup"

# 1. Installa Nginx
echo "📦 Installazione Nginx..."
if command -v yum &> /dev/null; then
    # Amazon Linux
    sudo yum update -y
    sudo amazon-linux-extras install nginx1 -y
elif command -v apt &> /dev/null; then
    # Ubuntu/Debian
    sudo apt update
    sudo apt install nginx -y
fi

# 2. Copia la configurazione
echo "⚙️ Configurazione Nginx..."
sudo cp nginx-streamlit.conf /etc/nginx/conf.d/streamlit-app.conf

# Test configurazione
sudo nginx -t

# 3. Avvia Nginx
echo "🔄 Avvio Nginx..."
sudo systemctl start nginx
sudo systemctl enable nginx

# 4. Configura il firewall
echo "🔥 Configurazione Firewall..."
if command -v ufw &> /dev/null; then
    # Ubuntu
    sudo ufw allow 'Nginx Full'
    sudo ufw allow ssh
elif command -v firewall-cmd &> /dev/null; then
    # CentOS/RHEL
    sudo firewall-cmd --permanent --add-service=http
    sudo firewall-cmd --permanent --add-service=https
    sudo firewall-cmd --reload
fi

# 5. Modifica docker-compose per localhost binding
echo "🐳 Aggiornamento Docker Compose..."
sed -i 's/- "${STREAMLIT_PORT:-8501}:8501"/- "127.0.0.1:8501:8501"/' docker-compose.yml

# 6. Riavvia i container
echo "🔄 Riavvio container..."
docker compose down
docker compose up -d

echo "✅ Installazione completata!"
echo "🌐 Il tuo sito è ora disponibile su:"
echo "   - HTTP: http://$(curl -s http://169.254.169.254/latest/meta-data/public-ipv4)/"
echo "   - Se hai un dominio: http://your-domain.com"
echo ""
echo "📋 Prossimi passi opzionali:"
echo "   1. Configura un dominio che punta al tuo IP EC2"
echo "   2. Installa SSL con: sudo certbot --nginx"
echo "   3. Monitora i log con: sudo tail -f /var/log/nginx/access.log"
