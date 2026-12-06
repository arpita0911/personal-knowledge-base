import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// The backend serves the built UI itself (python -m pkb serve). During development `npm run dev` proxies /api to it.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: { '/api': { target: 'http://127.0.0.1:8000', changeOrigin: false } },
  },
  build: { outDir: 'dist', sourcemap: false },
})
