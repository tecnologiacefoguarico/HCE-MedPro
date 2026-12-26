import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    port: 3000,
    host: '0.0.0.0',
    allowedHosts: ['localhost', 'hce.local', 'frontend', '127.0.0.1', 'all'],
    middlewareMode: false,
    hmr: {
      host: 'localhost',
      port: 443,
      protocol: 'wss',
    },
    proxy: {
      '/api': {
        target: 'https://localhost',
        changeOrigin: true,
        secure: false,
      },
    },
  },
})
