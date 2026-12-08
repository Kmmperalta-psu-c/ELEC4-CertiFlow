// CertiFlow Certificate Management and Verification

(() => {

    const tableBody =
        document.getElementById("certificateTableBody");

    if (!tableBody) {
        return;
    }

    const search =
        document.getElementById("certificateSearch");

    const message =
        document.getElementById("certificateMessage");

    const verificationForm =
        document.getElementById("verificationForm");

    const verificationResult =
        document.getElementById("verificationResult");

    let certificates = [];

    function showMessage(element, text, type = "") {

        element.textContent = text;
        element.className = type;

    }

    function createCell(value) {

        const cell = document.createElement("td");

        cell.textContent = value ?? "";

        return cell;

    }

    function emptyTable(text) {

        tableBody.replaceChildren();

        const row = document.createElement("tr");
        const cell = createCell(text);

        cell.colSpan = 6;

        row.appendChild(cell);
        tableBody.appendChild(row);

    }

    // Render searchable certificate records

    function renderCertificates() {

        const keyword = search.value.trim().toLowerCase();

        const filtered = certificates.filter(certificate => {

            return [

                certificate.full_name,
                certificate.seminar_title,
                certificate.certificate_code,
                certificate.generated_at,
                certificate.status

            ].some(value =>

                String(value ?? "")
                    .toLowerCase()
                    .includes(keyword)

            );

        });

        tableBody.replaceChildren();

        if (filtered.length === 0) {

            emptyTable("No certificates found.");
            return;

        }

        filtered.forEach(certificate => {

            const row = document.createElement("tr");

            row.appendChild(
                createCell(certificate.full_name)
            );

            row.appendChild(
                createCell(certificate.seminar_title)
            );

            row.appendChild(
                createCell(certificate.certificate_code)
            );

            row.appendChild(
                createCell(certificate.generated_at)
            );

            // Certificate status

            const statusCell = document.createElement("td");
            const badge = document.createElement("span");

            badge.className =
                `status-badge ${certificate.status}`;

            badge.textContent = certificate.status;

            statusCell.appendChild(badge);
            row.appendChild(statusCell);

            // PDF download

            const actionCell = document.createElement("td");

            if (certificate.status === "generated") {

                const download = document.createElement("a");

                download.className = "download-button";

                download.textContent = "Download PDF";

                download.href =
                    `/api/certificates/${certificate.id}/download`;

                actionCell.appendChild(download);

            } else {

                actionCell.textContent = "Unavailable";

            }

            row.appendChild(actionCell);

            tableBody.appendChild(row);

        });

    }

    // Load actual database records

    async function loadCertificates() {

        try {

            const response = await fetch(
                "/api/certificates",
                { cache: "no-store" }
            );

            if (response.status === 401) {

                window.location.href = "/login";
                return;

            }

            if (!response.ok) {

                throw new Error(
                    "Unable to load certificate records."
                );

            }

            certificates = await response.json();

            renderCertificates();

            showMessage(message, "");

        } catch (error) {

            emptyTable("Unable to load certificates.");

            showMessage(
                message,
                error.message,
                "error"
            );

        }

    }

    // Certificate verification

    verificationForm.addEventListener("submit", async event => {

        event.preventDefault();

        const code = document
            .getElementById("verificationCode")
            .value.trim()
            .toUpperCase();

        if (!code) {

            showMessage(
                verificationResult,
                "Please enter a certificate ID.",
                "error"
            );

            return;

        }

        showMessage(
            verificationResult,
            "Verifying certificate..."
        );

        try {

            const response = await fetch(
                `/api/certificates/verify/${encodeURIComponent(code)}`,
                { cache: "no-store" }
            );

            const result = await response.json();

            if (response.status === 404) {

                showMessage(
                    verificationResult,
                    "Certificate not found.",
                    "error"
                );

                return;

            }

            if (!response.ok) {

                throw new Error("Verification request failed.");

            }

            if (result.valid) {

                showMessage(
                    verificationResult,
                    "Valid certificate. This certificate ID is registered in CertiFlow.",
                    "success"
                );

            } else {

                showMessage(
                    verificationResult,
                    "This certificate is not valid.",
                    "error"
                );

            }

        } catch (error) {

            showMessage(
                verificationResult,
                error.message,
                "error"
            );

        }

    });

    // Search and refresh

    search.addEventListener(
        "input",
        renderCertificates
    );

    document.getElementById("refreshCertificatesButton")
        .addEventListener("click", loadCertificates);

    window.addEventListener(
        "certiflow:certificates-updated",
        loadCertificates
    );

    loadCertificates();

})();
