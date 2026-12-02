import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'
import { VitePWA } from 'vite-plugin-pwa'

// In dev, /api is proxied to the FastAPI backend so the browser never needs
// to know its address (and no key ever reaches the frontend bundle).
export default defineConfig({
  plugins: [
    react(),
    tailwindcss(),
    // Installable web app: iPhone (Safari > Share > Add to Home Screen) and Android.
    VitePWA({
      registerType: 'autoUpdate', // a new deploy replaces the cached app on next launch
      includeAssets: ['favicon.svg', 'icons/apple-touch-icon-180.png'],
      manifest: {
        id: '/', // stable app identity, so Android keeps it as the same app across updates
        name: 'Research Hub',
        short_name: 'Research Hub',
        description: 'Trouvez les thèses et articles sur votre sujet de recherche, avec des résumés cités par l’IA.',
        lang: 'fr',
        start_url: '/',
        scope: '/',
        display: 'standalone',
        orientation: 'portrait',
        categories: ['education', 'productivity'],
        background_color: '#f6f7fb',
        theme_color: '#3a3fd6',
        icons: [
          { src: '/icons/icon-192.png', sizes: '192x192', type: 'image/png' },
          { src: '/icons/icon-512.png', sizes: '512x512', type: 'image/png' },
          { src: '/icons/icon-maskable-512.png', sizes: '512x512', type: 'image/png', purpose: 'maskable' },
        ],
      },
      workbox: {
        // Cache the app itself (HTML, JS, CSS, fonts, icons) so it opens without network
        // and the saved reading list stays usable offline. API calls are never cached:
        // search results and summaries always come fresh from the backend.
        globPatterns: ['**/*.{js,css,html,svg,png,woff2}'],
        navigateFallback: '/index.html',
        navigateFallbackDenylist: [/^\/api\//],
        cleanupOutdatedCaches: true,
      },
    }),
  ],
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
