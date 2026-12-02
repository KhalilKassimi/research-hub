import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// In dev, /api is proxied to the FastAPI backend so the browser never needs
// to know its address (and no key ever reaches the frontend bundle).
export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    port: 5173,
    proxy: {
      // 127.0.0.1, not localhost: Node resolves localhost to ::1 (IPv6) first,
      // while uvicorn listens on IPv4 only.
      '/api': {
        target: 'http://127.0.0.1:8000',
        configure: (proxy) => {
          // Backend down -> 502, so the UI can say "server unreachable".
          proxy.on('error', (_err, _req, res) => {
            if ('writeHead' in res && !res.headersSent) {
              res.writeHead(502, { 'Content-Type': 'text/plain' })
              res.end('Backend unreachable')
            }
          })
        },
      },
    },
  },
})
