FROM node:20-alpine

WORKDIR /app

# Instalar curl para el healthcheck de docker-compose
RUN apk add --no-cache curl

# Instalar dependencias
COPY package*.json ./
RUN npm install

# Copiar el resto del código
COPY . .

# Exponer el puerto de desarrollo
EXPOSE 3000

# Comando para correr Vite en modo desarrollo expuesto a todas las interfaces
CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0", "--port", "3000"]
