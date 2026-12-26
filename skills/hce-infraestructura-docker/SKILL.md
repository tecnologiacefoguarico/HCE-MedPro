---
name: hce-infraestructura-docker
description: >
  Skill de infraestructura y DevOps para el Sistema HCE Médico On-Premise.
  Especializada en: Docker Compose multi-servicio (FastAPI + React + PostgreSQL + 
  Orthanc PACS + OHIF Viewer + Nginx + MinIO), configuración Orthanc con PostgreSQL 
  como índice DICOM, OHIF Viewer integrado con Orthanc, Nginx como reverse proxy 
  con SSL/TLS, redes Docker segmentadas, volúmenes persistentes, health checks,
  restart policies, variables de entorno seguras, scripts de inicio/respaldo,
  monitoreo con Prometheus + Grafana (opcional), y resolución de problemas de conectividad.
  
  USAR SIEMPRE QUE se trabaje en: docker-compose.yml, Dockerfiles, configuración Nginx,
  configuración Orthanc, integración OHIF-Orthanc, redes Docker, volúmenes persistentes,
  despliegue on-premise, scripts de backup, variables de entorno, certificados SSL,
  monitoreo de servicios, o cualquier aspecto de infraestructura del HCE.
---

# Skill Infraestructura Docker — HCE Médico

## Arquitectura de Servicios

```
Internet / Red Local
        │
        ▼
   ┌─────────┐
   │  Nginx   │  Reverse Proxy + SSL
   │ :80/:443 │
   └─────────┘
        │
   ┌────┼────────────────────────────────┐
   │    │    Red Docker: hce-network      │
   │    ▼                                │
   │ ┌──────┐  ┌──────────┐  ┌────────┐ │
   │ │React │  │ FastAPI  │  │ OHIF   │ │
   │ │:3000 │  │  :8000   │  │ :3001  │ │
   │ └──────┘  └────┬─────┘  └───┬────┘ │
   │                │             │      │
   │         ┌──────▼──────┐     │      │
   │         │ PostgreSQL  │     │      │
   │         │   :5432     │     │      │
   │         └─────────────┘     │      │
   │                             │      │
   │         ┌───────────────────▼──┐   │
   │         │  Orthanc PACS :8042  │   │
   │         │  DICOM :4242         │   │
   │         └──────────────────────┘   │
   │                                    │
   │         ┌──────────────────────┐   │
   │         │  MinIO (S3 Local)    │   │
   │         │  :9000/:9001         │   │
   │         └──────────────────────┘   │
   └────────────────────────────────────┘
```

---

## docker-compose.yml — Configuración Completa

```yaml
# docker-compose.yml
version: '3.9'

services:
  
  # ═══════════════════════════════════════
  # NGINX — Reverse Proxy + SSL
  # ═══════════════════════════════════════
  nginx:
    image: nginx:1.25-alpine
    container_name: hce-nginx
    restart: unless-stopped
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx/nginx.conf:/etc/nginx/nginx.conf:ro
      - ./nginx/conf.d:/etc/nginx/conf.d:ro
      - ./nginx/ssl:/etc/nginx/ssl:ro
      - nginx-logs:/var/log/nginx
    depends_on:
      - frontend
      - backend
      - ohif
    networks:
      - hce-network
    healthcheck:
      test: ["CMD", "nginx", "-t"]
      interval: 30s
      timeout: 10s
      retries: 3
  
  # ═══════════════════════════════════════
  # FRONTEND — React + TypeScript
  # ═══════════════════════════════════════
  frontend:
    build:
      context: ./frontend
      dockerfile: Dockerfile
      args:
        - REACT_APP_API_URL=http://localhost/api
        - REACT_APP_OHIF_URL=http://localhost/viewer
    container_name: hce-frontend
    restart: unless-stopped
    environment:
      - NODE_ENV=production
    networks:
      - hce-network
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:3000"]
      interval: 30s
      timeout: 10s
      retries: 3
  
  # ═══════════════════════════════════════
  # BACKEND — FastAPI + Python
  # ═══════════════════════════════════════
  backend:
    build:
      context: ./backend
      dockerfile: Dockerfile
    container_name: hce-backend
    restart: unless-stopped
    environment:
      - POSTGRES_HOST=postgres
      - POSTGRES_PORT=5432
      - POSTGRES_DB=${POSTGRES_DB}
      - POSTGRES_USER=${POSTGRES_USER}
      - POSTGRES_PASSWORD=${POSTGRES_PASSWORD}
      - SECRET_KEY=${SECRET_KEY}
      - ENCRYPTION_KEY=${ENCRYPTION_KEY}
      - ORTHANC_URL=http://orthanc:8042
      - ORTHANC_USER=${ORTHANC_USER}
      - ORTHANC_PASS=${ORTHANC_PASS}
      - ENVIRONMENT=production
    volumes:
      - backend-logs:/app/logs
    depends_on:
      postgres:
        condition: service_healthy
      orthanc:
        condition: service_healthy
    networks:
      - hce-network
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 30s
      timeout: 10s
      retries: 5
  
  # ═══════════════════════════════════════
  # POSTGRESQL — Base de Datos Principal
  # ═══════════════════════════════════════
  postgres:
    image: postgres:15-alpine
    container_name: hce-postgres
    restart: unless-stopped
    environment:
      - POSTGRES_DB=${POSTGRES_DB}
      - POSTGRES_USER=${POSTGRES_USER}
      - POSTGRES_PASSWORD=${POSTGRES_PASSWORD}
      - POSTGRES_INITDB_ARGS=--encoding=UTF-8 --locale=es_CO.UTF-8
    volumes:
      - postgres-data:/var/lib/postgresql/data
      - ./database/init:/docker-entrypoint-initdb.d:ro
      - ./database/backups:/var/backups/hce
    ports:
      - "127.0.0.1:5432:5432"  # Solo localhost, NO exponer al exterior
    networks:
      - hce-network
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U ${POSTGRES_USER} -d ${POSTGRES_DB}"]
      interval: 10s
      timeout: 5s
      retries: 5
    command: >
      postgres
      -c max_connections=200
      -c shared_buffers=256MB
      -c effective_cache_size=1GB
      -c maintenance_work_mem=64MB
      -c checkpoint_completion_target=0.9
      -c wal_buffers=16MB
      -c default_statistics_target=100
      -c log_statement=mod
      -c log_connections=on
  
  # ═══════════════════════════════════════
  # ORTHANC — PACS DICOM
  # ═══════════════════════════════════════
  orthanc:
    image: orthancteam/orthanc:latest
    container_name: hce-orthanc
    restart: unless-stopped
    environment:
      - ORTHANC__NAME=HCE-MedPro-PACS
      - ORTHANC__REGISTERED_USERS__${ORTHANC_USER}=${ORTHANC_PASS}
      - ORTHANC__AUTHENTICATION_ENABLED=true
      - ORTHANC__HTTP_PORT=8042
      - ORTHANC__DICOM_PORT=4242
      # PostgreSQL para índice DICOM
      - ORTHANC__POSTGRESQL__ENABLE_INDEX=true
      - ORTHANC__POSTGRESQL__HOST=postgres
      - ORTHANC__POSTGRESQL__PORT=5432
      - ORTHANC__POSTGRESQL__DATABASE=${ORTHANC_DB:-orthanc_db}
      - ORTHANC__POSTGRESQL__USERNAME=${ORTHANC_DB_USER:-orthanc_user}
      - ORTHANC__POSTGRESQL__PASSWORD=${ORTHANC_DB_PASS}
    volumes:
      - orthanc-data:/var/lib/orthanc/db
      - ./orthanc/orthanc.json:/etc/orthanc/orthanc.json:ro
    ports:
      - "127.0.0.1:8042:8042"   # Web UI (solo localhost)
      - "4242:4242"              # DICOM (necesita acceso desde equipos médicos)
    depends_on:
      postgres:
        condition: service_healthy
    networks:
      - hce-network
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8042/system"]
      interval: 30s
      timeout: 10s
      retries: 5
  
  # ═══════════════════════════════════════
  # OHIF VIEWER — Visor DICOM
  # ═══════════════════════════════════════
  ohif:
    image: ohif/app:latest
    container_name: hce-ohif
    restart: unless-stopped
    environment:
      - APP_CONFIG=/usr/share/nginx/html/app-config.js
    volumes:
      - ./ohif/app-config.js:/usr/share/nginx/html/app-config.js:ro
    depends_on:
      - orthanc
    networks:
      - hce-network
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:80"]
      interval: 30s
      timeout: 10s
      retries: 3
  
  # ═══════════════════════════════════════
  # BACKUP — Respaldo Automático
  # ═══════════════════════════════════════
  backup:
    image: postgres:15-alpine
    container_name: hce-backup
    restart: unless-stopped
    environment:
      - POSTGRES_HOST=postgres
      - POSTGRES_DB=${POSTGRES_DB}
      - POSTGRES_USER=${POSTGRES_USER}
      - PGPASSWORD=${POSTGRES_PASSWORD}
      - BACKUP_RETENTION_DAYS=${BACKUP_RETENTION_DAYS:-90}
    volumes:
      - ./database/backups:/backups
      - orthanc-data:/orthanc-data:ro
      - ./scripts/backup.sh:/backup.sh:ro
    depends_on:
      postgres:
        condition: service_healthy
    networks:
      - hce-network
    command: >
      sh -c "apk add --no-cache dcron && 
             echo '0 2 * * * /bin/sh /backup.sh >> /var/log/backup.log 2>&1' | crontab - &&
             crond -f"

# ═══════════════════════════════════════
# REDES
# ═══════════════════════════════════════
networks:
  hce-network:
    driver: bridge
    ipam:
      config:
        - subnet: 172.20.0.0/16

# ═══════════════════════════════════════
# VOLÚMENES PERSISTENTES
# ═══════════════════════════════════════
volumes:
  postgres-data:
    driver: local
    driver_opts:
      type: none
      o: bind
      device: ${DATA_PATH:-./data}/postgres
  orthanc-data:
    driver: local
    driver_opts:
      type: none
      o: bind
      device: ${DATA_PATH:-./data}/orthanc
  nginx-logs:
    driver: local
  backend-logs:
    driver: local
```

---

## Configuración Nginx

```nginx
# nginx/conf.d/hce.conf
upstream frontend { server frontend:3000; }
upstream backend  { server backend:8000;  }
upstream ohif     { server ohif:80;       }
upstream orthanc  { server orthanc:8042;  }

# Redirección HTTP → HTTPS
server {
    listen 80;
    server_name _;
    return 301 https://$host$request_uri;
}

server {
    listen 443 ssl http2;
    server_name hce.local localhost;
    
    ssl_certificate     /etc/nginx/ssl/hce.crt;
    ssl_certificate_key /etc/nginx/ssl/hce.key;
    ssl_protocols       TLSv1.2 TLSv1.3;
    ssl_ciphers         ECDHE-RSA-AES256-GCM-SHA512:DHE-RSA-AES256-GCM-SHA512;
    
    # Headers de seguridad
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
    add_header X-Frame-Options "SAMEORIGIN" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header X-XSS-Protection "1; mode=block" always;
    add_header Referrer-Policy "strict-origin-when-cross-origin" always;
    add_header Content-Security-Policy "default-src 'self'; frame-src 'self'; img-src 'self' data: blob:; script-src 'self' 'unsafe-inline';" always;
    
    # Tamaño máximo para subida de imágenes DICOM
    client_max_body_size 500M;
    
    # Frontend React
    location / {
        proxy_pass http://frontend;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
    
    # Backend API
    location /api/ {
        proxy_pass http://backend/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        
        # Timeouts para operaciones largas (generación de informes)
        proxy_read_timeout 120s;
        proxy_connect_timeout 30s;
    }
    
    # OHIF Viewer
    location /viewer/ {
        proxy_pass http://ohif/;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
    }
    
    # Orthanc PACS (solo interno)
    location /pacs/ {
        proxy_pass http://orthanc/;
        # IMPORTANTE: Orthanc no debe ser accesible desde Internet
        # Solo desde la red interna del hospital
    }
}
```

---

## Configuración OHIF Viewer

```javascript
// ohif/app-config.js
window.config = {
  routerBasename: '/viewer',
  
  // Conectar con Orthanc local
  dataSources: [
    {
      namespace: '@ohif/extension-default.dataSourcesModule.dicomweb',
      sourceName: 'dicomweb',
      configuration: {
        friendlyName: 'HCE-MedPro PACS',
        name: 'DCM4CHEE',
        wadoUriRoot: '/pacs/wado',
        qidoRoot: '/pacs/dicom-web',
        wadoRoot: '/pacs/dicom-web',
        qidoSupportsIncludeField: false,
        imageRendering: 'wadors',
        thumbnailRendering: 'wadors',
        enableStudyLazyLoad: true,
        supportsFuzzyMatching: false,
        supportsWildcard: true,
        staticWado: false,
        singlepart: false,
        dicomUploadEnabled: true,
        omitQuotationForMultipartRequest: true,
      },
    },
  ],
  
  defaultDataSourceName: 'dicomweb',
  
  // Herramientas habilitadas para diagnóstico
  hotkeys: [
    { commandName: 'incrementActiveViewport', label: 'Siguiente imagen', keys: ['ArrowRight'] },
    { commandName: 'decrementActiveViewport', label: 'Imagen anterior', keys: ['ArrowLeft'] },
    { commandName: 'rotateViewportCW', label: 'Rotar', keys: ['r'] },
    { commandName: 'flipViewportHorizontal', label: 'Voltear H', keys: ['h'] },
    { commandName: 'toggleCine', label: 'Modo Cine', keys: ['Space'] },
  ],
  
  // Idioma español
  language: 'es-CO',
};
```

---

## Generación de Certificados SSL (On-Premise)

```bash
#!/bin/bash
# scripts/gen-ssl.sh
# Generar certificados autofirmados para desarrollo/on-premise

SSL_DIR="./nginx/ssl"
mkdir -p "$SSL_DIR"

# Certificado con SAN para múltiples dominios
openssl req -x509 -nodes -days 3650 -newkey rsa:2048 \
  -keyout "$SSL_DIR/hce.key" \
  -out "$SSL_DIR/hce.crt" \
  -subj "/C=CO/ST=Cundinamarca/L=Bogota/O=HCE-MedPro/CN=hce.local" \
  -extensions v3_req \
  -config <(cat <<EOF
[req]
distinguished_name = req_distinguished_name
req_extensions = v3_req
[req_distinguished_name]
[v3_req]
subjectAltName = @alt_names
[alt_names]
DNS.1 = hce.local
DNS.2 = localhost
IP.1 = 127.0.0.1
IP.2 = 192.168.1.0/24
EOF
)

chmod 600 "$SSL_DIR/hce.key"
echo "Certificados generados en $SSL_DIR"
echo "IMPORTANTE: Importar hce.crt como CA raíz de confianza en navegadores clínicos"
```

---

## Comando de Inicio del Sistema

```bash
#!/bin/bash
# scripts/start.sh — Inicio completo del sistema HCE

echo "╔═══════════════════════════════════╗"
echo "║   HCE-MedPro — Inicio del Sistema ║"
echo "╚═══════════════════════════════════╝"

# Verificar prerequisitos
command -v docker >/dev/null 2>&1 || { echo "Docker no instalado"; exit 1; }
command -v docker-compose >/dev/null 2>&1 || { echo "Docker Compose no instalado"; exit 1; }

# Crear directorios de datos
mkdir -p ./data/{postgres,orthanc} ./database/backups ./nginx/ssl ./logs

# Generar SSL si no existe
[ ! -f "./nginx/ssl/hce.crt" ] && ./scripts/gen-ssl.sh

# Copiar .env si no existe
[ ! -f ".env" ] && cp .env.example .env && echo "⚠ Configura .env antes de continuar"

# Iniciar servicios
docker-compose up -d

# Esperar a que estén listos
echo "Esperando servicios..."
sleep 15

# Verificar salud
echo "Estado de servicios:"
docker-compose ps

echo ""
echo "✅ Sistema HCE-MedPro disponible en:"
echo "   🏥 Aplicación:  https://localhost"
echo "   📡 API Docs:    https://localhost/api/docs (solo modo DEBUG)"
echo "   🔬 PACS:        https://localhost/pacs"
echo "   🖼  OHIF Viewer: https://localhost/viewer"
```
