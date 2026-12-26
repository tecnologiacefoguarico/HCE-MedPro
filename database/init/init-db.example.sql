-- Crear base de datos y usuario para Orthanc PACS
-- IMPORTANTE: Reemplazar por ORTHANC_DB_PASS de su archivo .env antes de desplegar
CREATE USER orthanc_user WITH PASSWORD 'CAMBIAR_ORTHANC_DB_PASS';
CREATE DATABASE orthanc_db;
GRANT ALL PRIVILEGES ON DATABASE orthanc_db TO orthanc_user;

-- Habilitar extensiones necesarias si aplica
\c orthanc_db;
GRANT ALL ON SCHEMA public TO orthanc_user;

\c hce_medpro;
-- Asegurar permisos para la base de datos principal
GRANT ALL PRIVILEGES ON DATABASE hce_medpro TO hce_user;
