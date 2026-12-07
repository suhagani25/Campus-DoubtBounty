"use strict";

(function () {
    const isLocal =
        window.location.hostname === "127.0.0.1" ||
        window.location.hostname === "localhost" ||
        window.location.protocol === "file:";

    window.DOUBTBOUNTY_CONFIG = {
        API_BASE_URL: isLocal
            ? "http://127.0.0.1:8000"
            : "https://doubtbounty-api.onrender.com",
    };
})();
