#!/bin/sh
# scripts/backup.sh
# Script de respaldo automatizado para HCE-MedPro

TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
BACKUP_DIR="/backups"
RETENTION_DAYS=${BACKUP_RETENTION_DAYS:-90}

echo "=== INICIANDO RESPALDO: $TIMESTAMP ==="

# 1. Respaldar base de datos HCE-MedPro
echo "Respaldando base de datos clinica: $PGDATABASE..."
pg_dump -h "$PGHOST" -U "$PGUSER" -d "$PGDATABASE" -F c -b -v -f "$BACKUP_DIR/db_hce_$TIMESTAMP.backup"
if [ $? -eq 0 ]; then
    echo "✔ Respaldo de base de datos clinica completado exitosamente."
else
    echo "❌ ERROR al respaldar base de datos clinica."
fi

# 2. Respaldar base de datos Orthanc
# Nota: orthanc_db es propiedad del usuario orthanc_user, no de hce_user.
# Usamos PGPASSWORD con las credenciales de orthanc (ORTHANC_DB_PASS).
echo "Respaldando base de datos PACS: orthanc_db..."
PGPASSWORD="${ORTHANC_DB_PASS}" pg_dump -h "$PGHOST" -U "orthanc_user" -d "orthanc_db" -F c -b -v -f "$BACKUP_DIR/db_orthanc_$TIMESTAMP.backup"
if [ $? -eq 0 ]; then
    echo "✔ Respaldo de base de datos PACS completado exitosamente."
else
    echo "❌ ERROR al respaldar base de datos PACS."
fi

# 3. Respaldar archivos físicos de Orthanc
echo "Respaldando archivos fisicos de Orthanc..."
tar -czf "$BACKUP_DIR/orthanc_files_$TIMESTAMP.tar.gz" -C /orthanc-data .
if [ $? -eq 0 ]; then
    echo "✔ Respaldo de archivos fisicos de Orthanc completado exitosamente."
else
    echo "❌ ERROR al respaldar archivos fisicos de Orthanc."
fi

# 4. Limpieza de respaldos antiguos (Retención)
echo "Aplicando politica de retencion ($RETENTION_DAYS dias)..."
find "$BACKUP_DIR" -type f -mtime +$RETENTION_DAYS -name "*.backup" -exec rm -f {} \;
find "$BACKUP_DIR" -type f -mtime +$RETENTION_DAYS -name "*.tar.gz" -exec rm -f {} \;
echo "✔ Limpieza completada."

echo "=== RESPALDO COMPLETADO EN $TIMESTAMP ==="
