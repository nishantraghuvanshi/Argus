import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    port: 5173,
    proxy: {
      '/stream':   'http://localhost:8000',
      '/events':   'http://localhost:8000',
      '/approve':  'http://localhost:8000',
      '/history':  'http://localhost:8000',
      '/trigger':  'http://localhost:8000',
      '/debug':    'http://localhost:8000',
      '/scenarios':'http://localhost:8000',
      '/health':   'http://localhost:8000',
    },
  },
})
