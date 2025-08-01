#!/bin/bash
# Script completo per installazione SSL con Let's Encrypt

set -e

DOMAIN="<your-domain.com>"
WWW_DOMAIN="www.<your-domain.com>"

echo "🔒 Installazione SSL per $DOMAIN"

# 1. Installa certbot
echo "📦 Installazione Certbot..."
if command -v yum &> /dev/null; then
    # Amazon Linux
    sudo yum update -y
    sudo yum install certbot python3-certbot-nginx -y
elif command -v apt &> /dev/null; then
    # Ubuntu/Debian
    sudo apt update
    sudo apt install certbot python3-certbot-nginx -y
fi

# 2. Verifica nginx
echo "⚙️ Verifica Nginx..."
sudo nginx -t
sudo systemctl reload nginx

# 3. Controlla DNS
echo "🌐 Controllo DNS..."
echo "Verificando che $DOMAIN punti a questo server..."
PUBLIC_IP=$(curl -s http://169.254.169.254/latest/meta-data/public-ipv4)
echo "IP pubblico di questa istanza: $PUBLIC_IP"

# Test DNS (opzionale, potrebbe fallire ma non bloccante)
set +e
RESOLVED_IP=$(nslookup $DOMAIN | grep -A1 "Name:" | grep "Address:" | awk '{print $2}' | head -1)
if [ "$RESOLVED_IP" = "$PUBLIC_IP" ]; then
    echo "✅ DNS configurato correttamente per $DOMAIN"
else
    echo "⚠️  DNS potrebbe non essere ancora propagato per $DOMAIN"
    echo "   Risolto a: $RESOLVED_IP, dovrebbe essere: $PUBLIC_IP"
    echo "   Continuando comunque..."
fi
set -e

# 4. Ottieni certificato SSL
echo "🔒 Ottenimento certificato SSL..."
sudo certbot --nginx -d $DOMAIN -d $WWW_DOMAIN --non-interactive --agree-tos --email admin@$DOMAIN

# 5. Test rinnovo automatico
echo "🔄 Test rinnovo automatico..."
sudo certbot renew --dry-run

# 6. Verifica configurazione finale
echo "✅ Verifica configurazione finale..."
sudo nginx -t

echo ""
echo "🎉 SSL installato con successo!"
echo "🌐 Il tuo sito è ora disponibile su:"
echo "   - HTTPS: https://$DOMAIN"
echo "   - HTTPS: https://$WWW_DOMAIN"
echo ""
echo "📋 Note importanti:"
echo "   - I certificati si rinnovano automaticamente"
echo "   - Il traffic HTTP viene automaticamente reindirizzato a HTTPS"
echo "   - I certificati scadono dopo 90 giorni ma si rinnovano automaticamente"
echo ""
echo "🔍 Per verificare lo stato SSL:"
echo "   sudo certbot certificates"
