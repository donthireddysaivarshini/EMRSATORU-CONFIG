import { fileURLToPath, URL } from 'node:url'

import vue from '@vitejs/plugin-vue'
import { defineConfig } from 'vite'
import { VitePWA } from 'vite-plugin-pwa'

import pkg from './package.json'

// Satoru: served by the exports service at <cht>/exports/builder/. A relative
// base (with the hash router) lets the same build work under any prefix.
const base = process.env.BASE_PATH ?? './'
// Satoru: no service worker — the builder sits behind the CHT login and the
// exports service marks every response no-store, so nothing is cached offline.
const pwaDisabled = process.env.SATORU_PWA !== '1'

export default defineConfig({
  base,
  plugins: [
    vue(),
    VitePWA({
      // 'prompt': the SW waits for updateSW() instead of auto-activating.
      // src/pwa/registerSW.ts layers the hybrid policy (auto-reload when
      // safe, sticky toast mid-edit) on top of this plumbing.
      disable: pwaDisabled,
      registerType: 'prompt',
      workbox: {
        globPatterns: ['**/*.{js,css,html,woff2,svg,png,ico}'],
        // @getodk/web-forms splits into lazy chunks of up to ~2.5 MB raw;
        // offline preview is the whole point, so raise workbox's 2 MB
        // default to precache them.
        maximumFileSizeToCacheInBytes: 8 * 1024 * 1024,
        navigateFallback: 'index.html',
      },
      manifest: {
        name: 'Satoru Form Builder',
        short_name: 'Form Builder',
        description: pkg.description,
        display: 'standalone',
        theme_color: '#5e6f47',
        background_color: '#f4f6f0',
        start_url: '.',
        scope: '.',
        icons: [
          { src: 'pwa-192x192.png', sizes: '192x192', type: 'image/png' },
          { src: 'pwa-512x512.png', sizes: '512x512', type: 'image/png' },
          { src: 'pwa-maskable-192x192.png', sizes: '192x192', type: 'image/png', purpose: 'maskable' },
          { src: 'pwa-maskable-512x512.png', sizes: '512x512', type: 'image/png', purpose: 'maskable' },
        ],
      },
      devOptions: { enabled: false },
    }),
  ],
  // vue-i18n esm-bundler feature flags: Composition API only, no devtools
  // payload, keep the runtime message compiler (catalog is plain JSON).
  define: {
    __VUE_I18N_FULL_INSTALL__: true,
    __VUE_I18N_LEGACY_API__: false,
    __INTLIFY_DROP_MESSAGE_COMPILER__: false,
    // Stamped into workspace archive manifests (src/types/globals.d.ts).
    __APP_VERSION__: JSON.stringify(pkg.version),
  },
  resolve: {
    alias: {
      '@': fileURLToPath(new URL('./src', import.meta.url)),
    },
  },
  build: {
    target: 'es2022',
    // @getodk/web-forms (~5 MB raw) is only ever dynamically imported
    // (src/preview/webFormsLoader.ts), so rolldown naturally emits it as
    // lazy chunks. Do NOT reintroduce a manualChunks group for it: under
    // rolldown a `id.includes('@getodk')` group swallows shared deps (Vue
    // itself), which makes the entry statically import the whole preview
    // engine and turns it render-blocking (Lighthouse mobile FCP went from
    // ~12 s to ~5 s when the group was removed — see
    // docs/specs/2026-07-27-1856-lighthouse-performance/). CI enforces this
    // via `pnpm check:bundle` (scripts/check-bundle-budget.mjs).
  },
})
