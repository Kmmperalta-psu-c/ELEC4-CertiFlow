/* Register the CertiFlow service worker. */

if ("serviceWorker" in navigator) {

    window.addEventListener("load", async () => {

        try {

            const registration =
                await navigator.serviceWorker.register(
                    "/service-worker.js",
                    {
                        scope: "/"
                    }
                );

            console.info(
                "CertiFlow PWA registered:",
                registration.scope
            );

        } catch (error) {

            console.error(
                "CertiFlow PWA registration failed:",
                error
            );

        }

    });

}
