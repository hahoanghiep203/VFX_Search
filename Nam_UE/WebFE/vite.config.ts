import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import { VitePWA } from 'vite-plugin-pwa';

export default defineConfig({
  plugins: [
    react(),
    VitePWA({
      registerType: 'autoUpdate',
      selfDestroying: true,
      manifest: {
        name: 'Niagara VFX 3D Search & Studio',
        short_name: 'VFX 3D Studio',
        description: 'Interactive 3D particle search, playback, and UE5 Niagara reference viewer for game VFX learners.',
        theme_color: '#0b1020',
        background_color: '#0b1020',
        display: 'standalone',
        icons: [
          {
            src: '/icon.svg',
            sizes: 'any',
            type: 'image/svg+xml',
            purpose: 'any maskable',
          },
        ],
      },
    }),
  ],
  build: {
    rollupOptions: {
      output: {},
    },
  },
  server: {
    host: true,
    port: 5173,
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8008',
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api/, ''),
      },
      '/vfxdata': {
        target: 'http://127.0.0.1:8008',
        changeOrigin: true,
      },
      '/ue5': {
        target: 'http://127.0.0.1:8009',
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/ue5/, ''),
      },
      '/ps-ws': {
        target: 'ws://127.0.0.1:8089',
        ws: true,
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/ps-ws/, ''),
      },
    },
  },
  preview: {
    host: true,
    port: 4173,
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8008',
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api/, ''),
      },
      '/vfxdata': {
        target: 'http://127.0.0.1:8008',
        changeOrigin: true,
      },
      '/ue5': {
        target: 'http://127.0.0.1:8009',
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/ue5/, ''),
      },
      '/ps-ws': {
        target: 'ws://127.0.0.1:8089',
        ws: true,
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/ps-ws/, ''),
      },
    },
  },
});
