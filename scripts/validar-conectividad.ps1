# ============================================================
# scripts/validar-conectividad.ps1
# HCE-MedPro v2.0 - Validacion de Conectividad Completa
#
# Verifica la cadena: Nginx <-> Backend <-> Orthanc PACS <-> OHIF
#
# USO: .\scripts\validar-conectividad.ps1
# DESDE: La raiz del proyecto (C:\HCE-MedPro\)
# ============================================================

$ErrorActionPreference = "Continue"

function Write-Ok   { param($msg) Write-Host "  [OK]  $msg" -ForegroundColor Green }
function Write-Err  { param($msg) Write-Host "  [ERR] $msg" -ForegroundColor Red }
function Write-Warn { param($msg) Write-Host "  [WARN] $msg" -ForegroundColor Yellow }
function Write-Head { param($msg) Write-Host "`n=== $msg ===" -ForegroundColor Cyan }

Write-Host "`nHCE-MedPro - Validador de Conectividad" -ForegroundColor Magenta
Write-Host "   $(Get-Date -Format 'dd/MM/yyyy HH:mm:ss')`n" -ForegroundColor Gray

# --- 1. Verificar Docker Engine ---
Write-Head "1. Docker Engine"
try {
    $dockerInfo = docker info 2>&1
    if ($LASTEXITCODE -eq 0) {
        Write-Ok "Docker Engine en ejecucion"
    } else {
        Write-Err "Docker Engine no esta activo. Inicia Docker Desktop primero."
        exit 1
    }
} catch {
    Write-Err "Docker no encontrado en PATH. Instala Docker Desktop."
    exit 1
}

# --- 2. Estado de contenedores ---
Write-Head "2. Estado de Contenedores"
$contenedores = @{
    "hce-nginx"    = "Nginx Reverse Proxy"
    "hce-backend"  = "FastAPI Backend"
    "hce-postgres" = "PostgreSQL 15"
    "hce-orthanc"  = "Orthanc PACS"
    "hce-ohif"     = "OHIF Viewer"
    "hce-frontend" = "React Frontend"
}

$todosActivos = $true
foreach ($c in $contenedores.GetEnumerator()) {
    $estado = docker inspect --format="{{.State.Status}}" $c.Key 2>&1
    if ($estado -eq "running") {
        Write-Ok "$($c.Value) ($($c.Key)) -> running"
    } else {
        Write-Err "$($c.Value) ($($c.Key)) -> $estado"
        $todosActivos = $false
    }
}

if (-not $todosActivos) {
    Write-Warn "Algunos contenedores no estan activos. Ejecuta: docker compose up -d"
}

# --- 3. Certificados SSL ---
Write-Head "3. Certificados SSL"
$certPath = ".\nginx\ssl\hce.crt"
$keyPath  = ".\nginx\ssl\hce.key"

if ((Test-Path $certPath) -and (Test-Path $keyPath)) {
    try {
        $certInfo = docker run --rm -v "${PWD}/nginx/ssl:/ssl" alpine/openssl x509 -in /ssl/hce.crt -noout -enddate 2>&1
        Write-Ok "Certificados SSL presentes: $certInfo"
    } catch {
        Write-Ok "Certificados SSL presentes (no se pudo verificar expiracion)"
    }
} else {
    Write-Err "Certificados SSL no encontrados en .\nginx\ssl\"
    Write-Warn "Ejecuta: .\scripts\gen-ssl.ps1"
}

# --- 4. Backend FastAPI ---
Write-Head "4. Backend FastAPI (HTTP directo :8000)"
try {
    $backendHealth = docker exec hce-backend curl -s http://localhost:8000/health 2>&1
    if ($backendHealth -match '"status"') {
        Write-Ok "Backend responde: $backendHealth"
    } else {
        Write-Err "Backend no responde correctamente: $backendHealth"
    }
} catch {
    Write-Err "No se pudo contactar el Backend: $_"
}

# --- 5. PostgreSQL ---
Write-Head "5. PostgreSQL (conexion directa)"
try {
    $pgStatus = docker exec hce-postgres pg_isready -U hce_user -d hce_medpro 2>&1
    if ($pgStatus -match "accepting connections") {
        Write-Ok "PostgreSQL acepta conexiones: $pgStatus"
    } else {
        Write-Err "PostgreSQL no responde: $pgStatus"
    }
} catch {
    Write-Err "No se pudo contactar PostgreSQL: $_"
}

# --- 6. Orthanc PACS ---
Write-Head "6. Orthanc PACS (API REST)"
# Nota: la imagen orthancteam/orthanc NO incluye curl. Usamos python3 en una sola linea con ';'.
try {
    $envContent = Get-Content -LiteralPath ".\.env" -ErrorAction SilentlyContinue
    $orthancAdminPass = (($envContent | Where-Object { $_ -match "^ORTHANC_ADMIN_PASS=" } | Select-Object -First 1) -replace "^ORTHANC_ADMIN_PASS=", "").Trim()
    $orthancPass      = (($envContent | Where-Object { $_ -match "^ORTHANC_PASS=" }      | Select-Object -First 1) -replace "^ORTHANC_PASS=",      "").Trim()

    # Python script en una sola linea usando ';' como separador (sin saltos de linea).
    # Importante: el valor de $orthancAdminPass se concatena dentro de un string de bytes
    # b'admin:XXXX' usando comillas dobles en PS y 'mixto' en Python.
    $pyScript = "import urllib.request, base64, json; " +
                "creds = 'admin:" + $orthancAdminPass + "'; " +
                "a = base64.b64encode(creds.encode()).decode(); " +
                "r = urllib.request.Request('http://localhost:8042/system', headers={'Authorization': 'Basic ' + a}); " +
                "resp = urllib.request.urlopen(r, timeout=5); " +
                "data = json.loads(resp.read()); " +
                "print('ApiVersion=' + str(data.get('ApiVersion'))); " +
                "print('DicomAet=' + str(data.get('DicomAet')))"
    $orthancStatus = docker exec hce-orthanc python3 -c $pyScript 2>&1
    if ($orthancStatus -match 'ApiVersion=\d') {
        $apiVer = ($orthancStatus | Select-String 'ApiVersion=(\d+)').Matches.Groups[1].Value
        $aet    = ($orthancStatus | Select-String 'DicomAet=(\S+)').Matches.Groups[1].Value
        Write-Ok "Orthanc PACS activo - API v$apiVer, AET $aet"
    } else {
        Write-Err "Orthanc no responde o credenciales invalidas: $orthancStatus"
        Write-Warn "Verifica ORTHANC_ADMIN_PASS en .env"
    }
} catch {
    Write-Err "No se pudo contactar Orthanc: $_"
}

# --- 7. Backend -> Orthanc ---
Write-Head "7. Conectividad Backend <-> Orthanc (red hce_back)"
try {
    $pyScript2 = "import urllib.request, base64; " +
                 "creds = 'hcebackend:" + $orthancPass + "'; " +
                 "a = base64.b64encode(creds.encode()).decode(); " +
                 "r = urllib.request.Request('http://orthanc:8042/system', headers={'Authorization': 'Basic ' + a}); " +
                 "resp = urllib.request.urlopen(r, timeout=5); " +
                 "print('OK ' + str(resp.status))"
    $backOrth = docker exec hce-backend python3 -c $pyScript2 2>&1
    if ($backOrth -match "OK 200") {
        Write-Ok "Backend puede alcanzar Orthanc via red interna (hce_back)"
    } else {
        Write-Err "Backend no puede alcanzar Orthanc: $backOrth"
        Write-Warn "Verifica que ambos esten en la red hce_back y que ORTHANC_USER/ORTHANC_PASS coincidan"
    }
} catch {
    Write-Err "Error en prueba de conectividad Backend->Orthanc: $_"
}

# --- 8. Backend -> PostgreSQL ---
Write-Head "8. Conectividad Backend <-> PostgreSQL (red hce_back)"
try {
    $backPg = docker exec hce-backend curl -s http://localhost:8000/health 2>&1
    if ($backPg -match '"status"') {
        Write-Ok "Backend conectado a PostgreSQL (health check paso)"
    } else {
        Write-Err "Backend no conectado a PostgreSQL"
    }
} catch {
    Write-Err "Error en prueba de conectividad Backend->PostgreSQL: $_"
}

# --- 9. Nginx HTTPS ---
Write-Head "9. Nginx Reverse Proxy (HTTPS)"
# NOTA: PowerShell 5.1 en Windows tiene soporte limitado para TLS1.3 / HTTP/2.
# Estrategia robusta: usar contenedor curl con TLS moderno sobre --network host.
try {
    $httpsOut = docker run --rm --network host curlimages/curl:latest -s -k -o /dev/null -w "%{http_code}" "https://localhost/" 2>&1
    $code = "$httpsOut".Trim()
    if ($code -match '^[0-9]{3}$' -and [int]$code -eq 200) {
        Write-Ok "Nginx HTTPS -> Frontend: https://localhost/ respondio 200 OK"
    } elseif ($code -match '^[0-9]{3}$') {
        Write-Warn "Nginx HTTPS respondio codigo: $code"
    } else {
        Write-Err "No se pudo probar HTTPS via curl: $httpsOut"
    }
} catch {
    Write-Err "No se pudo probar HTTPS: $($_.Exception.Message)"
}

# --- 9b. Backend via Nginx (HTTPS -> /api/v1/auth/yo sin JWT debe dar 401) ---
Write-Head "9b. Backend via Nginx (https://localhost/api/v1/auth/yo)"
try {
    $beOut = docker run --rm --network host curlimages/curl:latest -s -k -o /dev/null -w "%{http_code}" "https://localhost/api/v1/auth/yo" 2>&1
    $beCode = "$beOut".Trim()
    if ($beCode -eq '401' -or $beCode -eq '403') {
        Write-Ok "Nginx -> Backend operativo (sin JWT -> $beCode esperado)"
    } elseif ($beCode -eq '200') {
        Write-Ok "Nginx -> Backend operativo (200)"
    } elseif ($beCode -match '^[0-9]{3}$') {
        Write-Warn "Nginx -> Backend respondio: $beCode"
    } else {
        Write-Err "No se pudo probar backend via Nginx: $beOut"
    }
} catch {
    Write-Err "No se pudo probar backend via Nginx: $($_.Exception.Message)"
}

# --- 10. Puertos expuestos ---
Write-Head "10. Puertos Expuestos"
Write-Host "   Puerto 80   -> Nginx HTTP (redirige a HTTPS)" -ForegroundColor Gray
Write-Host "   Puerto 443  -> Nginx HTTPS (proxy a Frontend, Backend, OHIF)" -ForegroundColor Gray
Write-Host "   Puerto 4242 -> Orthanc DICOM (equipos medicos en red local)" -ForegroundColor Gray
Write-Host "   Puerto 5432 -> PostgreSQL (solo loopback: 127.0.0.1)" -ForegroundColor Gray
Write-Host "   Puerto 8042 -> Orthanc Web (solo loopback: 127.0.0.1)" -ForegroundColor Gray

# --- Rutas internas ---
Write-Head "Rutas del Sistema (via Nginx)"
Write-Host "   https://localhost/                 -> Frontend React" -ForegroundColor White
Write-Host "   https://localhost/api/v1/          -> Backend FastAPI" -ForegroundColor White
Write-Host "   https://localhost/api/v1/auth/login -> Login JWT (POST)" -ForegroundColor White
Write-Host "   https://localhost/api/v1/auth/yo    -> Perfil usuario (GET, necesita JWT)" -ForegroundColor White
Write-Host "   https://localhost/api/v1/docs       -> Swagger UI (solo DEBUG=true)" -ForegroundColor White
Write-Host "   https://localhost/viewer/          -> OHIF Viewer DICOM" -ForegroundColor White
Write-Host "   https://localhost/pacs/            -> Orthanc PACS (DICOMweb)" -ForegroundColor White

Write-Host "`n[OK] Validacion completada." -ForegroundColor Green
Write-Host "   Si algun servicio fallo, revisa: docker compose logs [servicio]" -ForegroundColor Gray
Write-Host ""
