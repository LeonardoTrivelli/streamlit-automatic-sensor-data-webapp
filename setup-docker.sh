#!/bin/bash
# Script di installazione completo per Docker + Docker Compose su EC2

set -e

echo "🐳 Installazione Docker + Docker Compose"

# Funzione per rilevare la distribuzione
detect_os() {
    if [ -f /etc/os-release ]; then
        . /etc/os-release
        OS=$NAME
        VER=$VERSION_ID
    elif type lsb_release >/dev/null 2>&1; then
        OS=$(lsb_release -si)
        VER=$(lsb_release -sr)
    elif [ -f /etc/lsb-release ]; then
        . /etc/lsb-release
        OS=$DISTRIB_ID
        VER=$DISTRIB_RELEASE
    else
        OS=$(uname -s)
        VER=$(uname -r)
    fi
}

# 1. Rileva sistema operativo
detect_os
echo "📋 Sistema rilevato: $OS $VER"

# 2. Installa Docker
echo "📦 Installazione Docker..."

if [[ "$OS" == *"Amazon Linux"* ]]; then
    # Amazon Linux
    echo "🔧 Configurazione per Amazon Linux..."
    sudo yum update -y
    sudo yum install -y docker
    
elif [[ "$OS" == *"Ubuntu"* ]] || [[ "$OS" == *"Debian"* ]]; then
    # Ubuntu/Debian
    echo "🔧 Configurazione per Ubuntu/Debian..."
    
    # Rimuovi versioni precedenti
    sudo apt-get remove -y docker docker-engine docker.io containerd runc 2>/dev/null || true
    
    # Installa dipendenze
    sudo apt-get update
    sudo apt-get install -y \
        ca-certificates \
        curl \
        gnupg \
        lsb-release
    
    # Aggiungi chiave GPG Docker
    sudo mkdir -p /etc/apt/keyrings
    curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor -o /etc/apt/keyrings/docker.gpg
    
    # Aggiungi repository Docker
    echo \
    "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu \
    $(lsb_release -cs) stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null
    
    # Installa Docker Engine
    sudo apt-get update
    sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
    
elif [[ "$OS" == *"CentOS"* ]] || [[ "$OS" == *"Red Hat"* ]]; then
    # CentOS/RHEL
    echo "🔧 Configurazione per CentOS/RHEL..."
    sudo yum install -y yum-utils
    sudo yum-config-manager --add-repo https://download.docker.com/linux/centos/docker-ce.repo
    sudo yum install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
    
else
    echo "❌ Sistema operativo non supportato: $OS"
    exit 1
fi

# 3. Avvia e abilita Docker
echo "🔄 Avvio Docker..."
sudo systemctl start docker
sudo systemctl enable docker

# 4. Aggiungi utente corrente al gruppo docker
echo "👤 Configurazione permessi utente..."
sudo usermod -aG docker $USER

# 5. Installa Docker Compose (se non già presente)
echo "📦 Verifica Docker Compose..."
if ! docker compose version &> /dev/null; then
    echo "🔧 Installazione Docker Compose..."
    
    # Installa Docker Compose standalone
    DOCKER_COMPOSE_VERSION=$(curl -s https://api.github.com/repos/docker/compose/releases/latest | grep 'tag_name' | cut -d\" -f4)
    sudo curl -L "https://github.com/docker/compose/releases/download/${DOCKER_COMPOSE_VERSION}/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
    sudo chmod +x /usr/local/bin/docker-compose
    
    # Crea symlink per compatibilità
    sudo ln -sf /usr/local/bin/docker-compose /usr/bin/docker-compose
else
    echo "✅ Docker Compose già installato"
fi

# 6. Verifica installazione
echo "🔍 Verifica installazione..."
docker --version
docker compose version

# 7. Test Docker
echo "🧪 Test Docker..."
sudo docker run --rm hello-world

# 8. Configura log rotation per Docker
echo "📝 Configurazione log rotation..."
sudo tee /etc/docker/daemon.json > /dev/null <<EOF
{
  "log-driver": "json-file",
  "log-opts": {
    "max-size": "10m",
    "max-file": "3"
  }
}
EOF

# Riavvia Docker per applicare le configurazioni
sudo systemctl restart docker

echo "✅ Installazione Docker completata!"
echo ""
echo "📋 Informazioni importanti:"
echo "   - Docker versione: $(docker --version)"
echo "   - Docker Compose versione: $(docker compose version --short)"
echo "   - Utente aggiunto al gruppo docker: $USER"
echo ""
echo "⚠️  IMPORTANTE: Per usare Docker senza sudo, fai logout e login oppure:"
echo "   newgrp docker"
echo ""
echo "🚀 Prossimi passi:"
echo "   1. Testa Docker: docker run hello-world"
echo "   2. Avvia il tuo progetto: docker compose up -d"
echo "   3. Monitora i container: docker compose ps"
echo ""
echo "📚 Comandi utili:"
echo "   - Visualizza container: docker ps"
echo "   - Visualizza log: docker compose logs -f"
echo "   - Ferma container: docker compose down"
echo "   - Ricostruisci: docker compose up --build -d"
