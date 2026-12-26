#!/bin/sh
set -e

MODEL_NAME="${WHISPER_MODEL:-small-q5_1}"
MODEL_DIR="/models"
MODEL_PATH="${MODEL_DIR}/ggml-${MODEL_NAME}.bin"
THREADS="${WHISPER_THREADS:-3}"

mkdir -p "${MODEL_DIR}"

if [ ! -f "${MODEL_PATH}" ]; then
    echo "⬇️ Descargando modelo whisper.cpp: ggml-${MODEL_NAME}.bin ..."
    MODEL_URL="https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-${MODEL_NAME}.bin"
    if command -v curl >/dev/null 2>&1; then
        curl -fL --retry 3 -o "${MODEL_PATH}.tmp" "${MODEL_URL}"
    elif command -v wget >/dev/null 2>&1; then
        wget -q -O "${MODEL_PATH}.tmp" "${MODEL_URL}"
    else
        echo "❌ No se encontró curl ni wget para descargar el modelo."
        exit 1
    fi
    mv "${MODEL_PATH}.tmp" "${MODEL_PATH}"
    echo "✅ Modelo descargado en ${MODEL_PATH}"
else
    echo "✅ Modelo ya disponible en ${MODEL_PATH}"
fi

echo "🚀 Iniciando whisper-server (modelo=${MODEL_NAME}, threads=${THREADS}, puerto=9000)..."
exec /app/build/bin/whisper-server \
    -m "${MODEL_PATH}" \
    --host 0.0.0.0 \
    --port 9000 \
    -t "${THREADS}" \
    -l es
