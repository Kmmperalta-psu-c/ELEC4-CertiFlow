(() => {
    "use strict";

    const body = document.getElementById("emailCertificateBody");

    if (!body) return;

    const logBody = document.getElementById("emailLogBody");
    const search = document.getElementById("emailSearch");
    const filter = document.getElementById("emailStatusFilter");
    const selectAll = document.getElementById("selectAllEmails");
    const batchButton = document.getElementById("sendSelectedEmails");
    const refreshButton = document.getElementById("refreshEmailButton");
    const message = document.getElementById("emailMessage");
    const modeNotice = document.getElementById("emailModeNotice");

    const csrfToken =
        document.getElementById("emailCsrfToken").value;

    let certificates = [];
    let selected = new Set();
    let mode = "preview";
    let busy = false;

    // DISPLAY NOTIFICATION

    function notify(text) {
        message.textContent = text;
    }

    // CREATE TABLE CELL

    function addCell(row, value) {

        const cell = row.insertCell();

        cell.textContent = value ?? "";

        return cell;
    }

    // EMPTY TABLE MESSAGE

    function emptyTable(target, text) {

        target.replaceChildren();

        const row = target.insertRow();
        const cell = row.insertCell();

        cell.colSpan = 6;
        cell.textContent = text;
    }

    // DELIVERY STATUS LABEL

    function statusLabel(status) {

        const labels = {

            not_sent: "Not sent",
            pending: "Pending",
            sent: "Sent",
            failed: "Failed"

        };

        return labels[status] || status;
    }

    function addStatus(row, status) {

        const cell = row.insertCell();
        const badge = document.createElement("span");

        badge.className = "status-badge email-status";

        badge.dataset.status = status;

        badge.textContent = statusLabel(status);

        cell.appendChild(badge);
    }

    // SEARCH AND FILTER

    function getVisibleRecords() {

        const query = search.value.trim().toLowerCase();

        return certificates.filter(item => {

            const content = [

                item.full_name,
                item.email,
                item.seminar_title

            ].join(" ").toLowerCase();

            const matchesStatus =

                filter.value === "all" ||

                item.delivery_status === filter.value;

            return content.includes(query) && matchesStatus;
        });
    }

    // EMAIL SUMMARY

    function updateSummary() {

        document.getElementById("mailTotal").textContent =
            certificates.length;

        document.getElementById("mailSent").textContent =
            certificates.filter(
                c => c.delivery_status === "sent"
            ).length;

        document.getElementById("mailPending").textContent =
            certificates.filter(
                c => ["pending", "not_sent"].includes(
                    c.delivery_status
                )
            ).length;

        document.getElementById("mailFailed").textContent =
            certificates.filter(
                c => c.delivery_status === "failed"
            ).length;
    }

    // UPDATE SELECTED RECIPIENTS

    function updateSelection() {

        const eligible = getVisibleRecords().filter(
            c => c.delivery_status !== "sent"
        );

        selectAll.checked =

            eligible.length > 0 &&

            eligible.every(c => selected.has(c.id));

        selectAll.indeterminate =

            !selectAll.checked &&

            eligible.some(c => selected.has(c.id));

        selectAll.disabled =
            busy || eligible.length === 0;

        batchButton.disabled =
            busy || selected.size === 0;

        const action = mode === "preview"

            ? "Preview Selected"

            : "Send Selected";

        batchButton.textContent =
            `${action} (${selected.size})`;
    }

    // DISPLAY CERTIFICATES

    function renderCertificates() {

        body.replaceChildren();

        const visible = getVisibleRecords();

        if (!visible.length) {

            emptyTable(
                body,
                "No matching certificates."
            );

            updateSelection();

            return;
        }

        visible.forEach(item => {

            const row = body.insertRow();

            const selectionCell = row.insertCell();

            const checkbox =
                document.createElement("input");

            checkbox.type = "checkbox";

            checkbox.setAttribute(

                "aria-label",

                `Select ${item.full_name}`

            );

            checkbox.checked =
                selected.has(item.id);

            checkbox.disabled =

                busy ||

                item.delivery_status === "sent";

            checkbox.addEventListener("change", () => {

                if (checkbox.checked) {

                    selected.add(item.id);

                } else {

                    selected.delete(item.id);

                }

                updateSelection();
            });

            selectionCell.appendChild(checkbox);

            addCell(row, item.full_name);

            addCell(row, item.email);

            addCell(row, item.seminar_title);

            addStatus(
                row,
                item.delivery_status
            );

            const actionCell = row.insertCell();

            const button =
                document.createElement("button");

            button.type = "button";

            button.className = "secondary-button";

            if (item.delivery_status === "sent") {

                button.textContent = "Sent";

                button.disabled = true;

            } else {

                button.textContent =

                    item.delivery_status === "failed"

                        ? "Retry"

                        : mode === "preview"

                            ? "Preview Email"

                            : "Send Email";

                button.disabled = busy;

                button.addEventListener("click", () => {

                    processEmails([item.id]);

                });
            }

            actionCell.appendChild(button);
        });

        updateSelection();
    }

    // DISPLAY DELIVERY HISTORY

    function renderLogs(logs) {

        logBody.replaceChildren();

        if (!logs.length) {

            emptyTable(

                logBody,

                "No delivery records yet."

            );

            return;
        }

        logs.forEach(item => {

            const row = logBody.insertRow();

            addCell(row, item.full_name);

            addCell(row, item.recipient_email);

            addCell(row, item.subject);

            addStatus(row, item.status);

            addCell(

                row,

                item.sent_at || item.created_at

            );

            const remarks = item.error_message ||

                (

                    item.status === "pending"

                        ? "Not delivered"

                        : item.status === "sent"

                            ? "Accepted by mail server"

                            : ""

                );

            addCell(row, remarks);
        });
    }

    // LOAD EMAIL DATA FROM REST API

    async function loadEmails() {

        try {

            const responses = await Promise.all([

                fetch("/api/email/certificates", {

                    cache: "no-store"

                }),

                fetch("/api/email/logs", {

                    cache: "no-store"

                })

            ]);

            if (responses.some(r => r.status === 401)) {

                window.location.href = "/login";

                return;
            }

            if (responses.some(r => !r.ok)) {

                throw new Error(

                    "Unable to load email records."

                );
            }

            const [data, history] =

                await Promise.all(

                    responses.map(r => r.json())

                );

            certificates = data.certificates;

            mode = data.mode;

            selected = new Set(

                [...selected].filter(id =>

                    certificates.some(

                        c => c.id === id &&

                        c.delivery_status !== "sent"

                    )

                )

            );

            modeNotice.textContent =

                mode === "preview"

                    ? "Preview Mode: Personalized emails are saved locally. No actual emails are sent."

                    : "SMTP Mode: Emails are sent through the configured mail server.";

            updateSummary();

            renderCertificates();

            renderLogs(history.logs);

        } catch (error) {

            notify(error.message);

            emptyTable(
                body,
                "Unable to load certificates."
            );

            batchButton.disabled = true;

            selectAll.disabled = true;
        }
    }

    // PROCESS SINGLE OR MULTIPLE EMAILS

    async function processEmails(ids) {

        if (busy || !ids.length) return;

        if (ids.length > 20) {

            notify(

                "Select a maximum of 20 certificates."

            );

            return;
        }

        const action = mode === "preview"

            ? "Generate email previews for"

            : "Send certificate emails to";

        if (!window.confirm(

            `${action} ${ids.length} recipient(s)?`

        )) return;

        busy = true;

        refreshButton.disabled = true;

        renderCertificates();

        notify("Processing certificate emails...");

        try {

            const response = await fetch(

                "/api/email/send-batch",

                {

                    method: "POST",

                    headers: {

                        "Content-Type": "application/json",

                        "X-CSRF-Token": csrfToken

                    },

                    body: JSON.stringify({

                        certificate_ids: ids

                    })
                }
            );

            if (response.status === 401) {

                window.location.href = "/login";

                return;
            }

            const result = await response.json();

            if (!response.ok) {

                throw new Error(

                    result.error ||

                    "Email processing failed."

                );
            }

            notify(

                `Processed: ${result.total} | ` +

                `Sent: ${result.sent} | ` +

                `Pending: ${result.pending} | ` +

                `Failed: ${result.failed} | ` +

                `Skipped: ${result.skipped}`

            );

            selected.clear();

            await loadEmails();

            if (

                typeof loadDashboardStats === "function"

            ) {

                loadDashboardStats();

            }

        } catch (error) {

            notify(error.message);

        } finally {

            busy = false;

            refreshButton.disabled = false;

            renderCertificates();
        }
    }

    // SELECT ALL VISIBLE RECIPIENTS

    selectAll.addEventListener("change", () => {

        getVisibleRecords().forEach(item => {

            if (item.delivery_status === "sent") return;

            if (selectAll.checked) {

                selected.add(item.id);

            } else {

                selected.delete(item.id);

            }
        });

        renderCertificates();
    });

    // EVENT LISTENERS

    search.addEventListener(

        "input",

        renderCertificates

    );

    filter.addEventListener(

        "change",

        renderCertificates

    );

    refreshButton.addEventListener(

        "click",

        loadEmails

    );

    batchButton.addEventListener("click", () => {

        processEmails([...selected]);

    });

    window.addEventListener(

        "certiflow:certificates-updated",

        loadEmails

    );

    // INITIAL DATA LOADING

    loadEmails();

})();
