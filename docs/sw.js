/* Service worker de Récap Actu : l'appli s'ouvre même sans connexion. */
const PREFIXE = "recap-actu-";
const VERSION = `${PREFIXE}v3`;
const COQUILLE = [
  "./",
  "index.html",
  "app.css",
  "app.js",
  "manifest.webmanifest",
  "icons/favicon.svg",
  "icons/icon-192.png",
  "icons/icon-512.png",
  "icons/apple-touch-icon.png",
];

self.addEventListener("install", (evenement) => {
  evenement.waitUntil(
    caches.open(VERSION).then((cache) => cache.addAll(COQUILLE)).then(() => self.skipWaiting()),
  );
});

self.addEventListener("activate", (evenement) => {
  evenement.waitUntil(
    caches.keys()
      .then((cles) => Promise.all(cles.filter((cle) => cle.startsWith(PREFIXE) && cle !== VERSION).map((cle) => caches.delete(cle))))
      .then(() => self.clients.claim()),
  );
});

self.addEventListener("fetch", (evenement) => {
  const requete = evenement.request;
  if (requete.method !== "GET") return;
  const url = new URL(requete.url);
  if (url.origin !== self.location.origin) return;
  if (url.pathname.includes("/agri/")) return;                 // l'appli Récap Agri a son propre service worker

  if (url.pathname.includes("/editions/")) {
    evenement.respondWith(reseauDabord(requete));            // éditions : toujours la version la plus récente
  } else if (requete.mode === "navigate") {
    evenement.respondWith(reseauDabord(requete, "index.html"));
  } else {
    evenement.respondWith(cacheDabord(evenement));           // fichiers de l'appli : instantané, mis à jour en fond
  }
});

async function reseauDabord(requete, repli) {
  const cache = await caches.open(VERSION);
  try {
    const reponse = await fetch(requete);
    // Les pages sont toutes rangées sous « index.html », quels que soient les paramètres de l'adresse.
    if (reponse.ok) await cache.put(repli || requete, reponse.clone());
    return reponse;
  } catch (erreur) {
    const enCache = repli ? await cache.match(repli) : await cache.match(requete, { ignoreSearch: true });
    if (!enCache) throw erreur;
    const entetes = new Headers(enCache.headers);
    entetes.set("X-Depuis-Cache", "1");
    return new Response(enCache.body, { status: enCache.status, statusText: enCache.statusText, headers: entetes });
  }
}

async function cacheDabord(evenement) {
  const cache = await caches.open(VERSION);
  const enCache = await cache.match(evenement.request);
  const reseau = fetch(evenement.request)
    .then((reponse) => {
      if (reponse.ok) cache.put(evenement.request, reponse.clone());
      return reponse;
    })
    .catch(() => null);
  evenement.waitUntil(reseau);
  return enCache || (await reseau) || Response.error();
}
