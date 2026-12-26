# scripts/gen-ssl.ps1
# Generar certificados autofirmados usando un contenedor Docker temporal con OpenSSL

$SSL_DIR = ".\nginx\ssl"
if (!(Test-Path $SSL_DIR)) {
    New-Item -ItemType Directory -Path $SSL_DIR -Force | Out-Null
}

Write-Host "Generando certificados SSL en $SSL_DIR usando Docker..."

# Comando Docker con alpine/openssl (se baja automáticamente si no existe)
docker run --rm -v "${PWD}/nginx/ssl:/export" alpine/openssl req -x509 -nodes -days 3650 -newkey rsa:2048 `
  -keyout /export/hce.key `
  -out /export/hce.crt `
  -subj "/C=CO/ST=Cundinamarca/L=Bogota/O=HCE-MedPro/CN=hce.local" `
  -addext "subjectAltName=DNS:hce.local,DNS:localhost,IP:127.0.0.1"

if ($LASTEXITCODE -eq 0) {
    Write-Host "✅ Certificados generados exitosamente en $SSL_DIR"
    Write-Host "   - Clave privada:  $SSL_DIR\hce.key"
    Write-Host "   - Certificado:    $SSL_DIR\hce.crt"
    Write-Host "👉 Recuerda importar hce.crt en las entidades de certificación de confianza de tu navegador."
} else {
    Write-Warning "❌ Error al generar los certificados usando Docker."
}
