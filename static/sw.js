// Service worker minimal : requis pour l'installabilite PWA (Chrome).
// Pas de cache : tout passe par le reseau pour toujours afficher le site a jour.
self.addEventListener('install', function (e) {
    self.skipWaiting();
});

self.addEventListener('activate', function (e) {
    e.waitUntil(self.clients.claim());
});

self.addEventListener('fetch', function () {
    // volontairement vide : requetes reseau par defaut
});
