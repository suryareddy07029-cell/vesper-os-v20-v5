const CACHE_NAME = 'vesper-os-v20-quant-pro-v10';
const ASSETS = ['./', './styles.css', './app.js', './studio3d.js', './pattern_engine.js', './quant_pro.js', './trading_studio.js', './gestures.js', './webxr_holo.js', './api-settings.js', './manifest.json'];
self.addEventListener('install', (e) => e.waitUntil(caches.open(CACHE_NAME).then((c) => c.addAll(ASSETS)).catch(() => {})));
self.addEventListener('fetch', (e) => {
  if (e.request.url.includes('/api/')) return;
  e.respondWith(caches.match(e.request).then((hit) => hit || fetch(e.request)));
});
