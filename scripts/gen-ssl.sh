#!/bin/bash
# scripts/gen-ssl.sh
# Generar certificados autofirmados usando un contenedor Docker temporal con OpenSSL

SSL_DIR="./nginx/ssl"
mkdir -p "$SSL_DIR"

echo "Generando certificados SSL en $SSL_DIR usando Docker..."

docker run --rm -v "${PWD}/nginx/ssl:/export" alpine/openssl req -x509 -nodes -days 3650 -newkey rsa:2048 \
  -keyout /export/hce.key \
  -out /export/hce.crt \
  -subj "/C=CO/ST=Cundinamarca/L=Bogota/O=HCE-MedPro/CN=hce.local" \
  -addext "subjectAltName=DNS:hce.local,DNS:localhost,IP:127.0.0.1"

if [ $? -eq 0 ]; then
    echo "✅ Certificados generados exitosamente en $SSL_DIR"
    echo "   - Clave privada:  $SSL_DIR/hce.key"
    echo "   - Certificado:    $SSL_DIR/hce.crt"
    echo "👉 Recuerda importar hce.crt en las entidades de certificación de confianza de tu navegador."
else
    echo "❌ Error al generar los certificados usando Docker."
fi
