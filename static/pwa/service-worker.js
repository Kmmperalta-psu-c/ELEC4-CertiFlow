/* CertiFlow Progressive Web App Service Worker */

const CACHE_NAME = "certiflow-pwa-v1";

const OFFLINE_PAGE = "/static/pwa/offline.html";

const PUBLIC_ASSETS = [

    OFFLINE_PAGE,

    "/static/pwa/manifest.json",

    "/static/pwa/icon-192.png",

    "/static/pwa/icon-512.png",

    "/static/pwa/icon-maskable-512.png"

];


/* INSTALL SERVICE WORKER */

self.addEventListener("install", event => {

    event.waitUntil(

        caches.open(CACHE_NAME)
            .then(cache => cache.addAll(PUBLIC_ASSETS))
            .then(() => self.skipWaiting())

    );

});


/* REMOVE OUTDATED CERTIFLOW CACHES */

self.addEventListener("activate", event => {

    event.waitUntil(

        caches.keys()
            .then(keys => {

                return Promise.all(

                    keys
                        .filter(key =>

                            key.startsWith("certiflow-pwa-") &&
                            key !== CACHE_NAME

                        )
                        .map(key => caches.delete(key))

                );

            })
            .then(() => self.clients.claim())

    );

});


/* NETWORK AND OFFLINE HANDLING */

self.addEventListener("fetch", event => {

    const request = event.request;

    const url = new URL(request.url);


    // Never intercept POST, PUT or DELETE requests.

    if (request.method !== "GET") {

        return;

    }


    // Never cache external services.

    if (url.origin !== self.location.origin) {

        return;

    }


    // Never cache API responses or certificate downloads.

    if (url.pathname.startsWith("/api/")) {

        return;

    }


    // Always fetch application pages from the network.
    // Display only the public offline page on failure.

    if (request.mode === "navigate") {

        event.respondWith(

            fetch(request, {
                cache: "no-store"
            })
                .catch(async () => {

                    const cache = await caches.open(
                        CACHE_NAME
                    );

                    return (
                        await cache.match(OFFLINE_PAGE)
                    ) || Response.error();

                })

        );

        return;

    }


    // Only explicitly approved public PWA assets
    // may be served from the cache.

    if (PUBLIC_ASSETS.includes(url.pathname)) {

        event.respondWith(

            caches.open(CACHE_NAME)
                .then(async cache => {

                    const cached = await cache.match(
                        url.pathname
                    );

                    return cached || fetch(request);

                })

        );

    }

});
