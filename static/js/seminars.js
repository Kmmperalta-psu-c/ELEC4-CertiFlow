// CertiFlow Seminar Management

(() => {
    const tableBody = document.getElementById("seminarTableBody");

    if (!tableBody) {
        return;
    }

    const modal = document.getElementById("seminarModal");
    const form = document.getElementById("seminarForm");
    const search = document.getElementById("seminarSearch");
    const message = document.getElementById("seminarMessage");
    const formMessage = document.getElementById("seminarFormMessage");

    const csrfToken =
        document.getElementById("seminarCsrfToken").value;

    let seminars = [];

    function showMessage(element, text, type = "") {
        element.textContent = text;
        element.className = type;
    }

    // REST API connection

    async function apiRequest(url, method = "GET", data = null) {
        const options = {
            method: method,
            cache: "no-store",
            headers: {
                "Content-Type": "application/json",
                "X-CSRF-Token": csrfToken
            }
        };

        if (data !== null) {
            options.body = JSON.stringify(data);
        }

        const response = await fetch(url, options);

        if (response.status === 401) {
            window.location.href = "/login";
            throw new Error("Please sign in again.");
        }

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.error || "Request failed.");
        }

        return result;
    }

    // Safe table cells

    function createCell(value) {
        const cell = document.createElement("td");
        cell.textContent = value;
        return cell;
    }

    // Display and search seminar records

    function renderSeminars() {
        const keyword = search.value.trim().toLowerCase();

        const filtered = seminars.filter((seminar) => {
            return [
                seminar.title,
                seminar.venue,
                seminar.seminar_date,
                seminar.status
            ].some((value) =>
                String(value).toLowerCase().includes(keyword)
            );
        });

        tableBody.replaceChildren();

        if (filtered.length === 0) {
            const row = document.createElement("tr");
            const cell = createCell("No seminars found.");

            cell.colSpan = 5;
            row.appendChild(cell);
            tableBody.appendChild(row);

            return;
        }

        filtered.forEach((seminar) => {
            const row = document.createElement("tr");

            row.appendChild(createCell(seminar.title));
            row.appendChild(createCell(seminar.venue));
            row.appendChild(createCell(seminar.seminar_date));

            const statusCell = document.createElement("td");
            const badge = document.createElement("span");

            badge.className = "status-badge " + seminar.status;
            badge.textContent = seminar.status;

            statusCell.appendChild(badge);
            row.appendChild(statusCell);

            const actionCell = document.createElement("td");
            const actions = document.createElement("div");

            actions.className = "action-buttons";

            const editButton = document.createElement("button");

            editButton.type = "button";
            editButton.className = "edit-button";
            editButton.textContent = "Edit";

            editButton.addEventListener("click", () => {
                openEditModal(seminar);
            });

            const deleteButton = document.createElement("button");

            deleteButton.type = "button";
            deleteButton.className = "delete-button";
            deleteButton.textContent = "Delete";

            deleteButton.addEventListener("click", () => {
                deleteSeminar(seminar);
            });

            actions.append(editButton, deleteButton);
            actionCell.appendChild(actions);
            row.appendChild(actionCell);

            tableBody.appendChild(row);
        });
    }

    // READ

    async function loadSeminars() {
        try {
            seminars = await apiRequest("/api/seminars");

            renderSeminars();
            return true;

        } catch (error) {
            tableBody.replaceChildren();

            const row = document.createElement("tr");
            const cell = createCell("Unable to load seminars.");

            cell.colSpan = 5;
            row.appendChild(cell);
            tableBody.appendChild(row);

            showMessage(message, error.message, "error");
            return false;
        }
    }

    // Add Seminar modal

    function openAddModal() {
        form.reset();

        document.getElementById("seminarId").value = "";

        document.getElementById("seminarModalTitle").textContent =
            "Add Seminar";

        showMessage(formMessage, "");

        modal.showModal();
    }

    // Edit Seminar modal

    function openEditModal(seminar) {
        document.getElementById("seminarModalTitle").textContent =
            "Edit Seminar";

        document.getElementById("seminarId").value =
            seminar.id;

        document.getElementById("seminarTitle").value =
            seminar.title;

        document.getElementById("seminarDescription").value =
            seminar.description || "";

        document.getElementById("seminarVenue").value =
            seminar.venue;

        document.getElementById("seminarDate").value =
            seminar.seminar_date;

        document.getElementById("seminarStatus").value =
            seminar.status;

        showMessage(formMessage, "");

        modal.showModal();
    }

    // CREATE and UPDATE

    form.addEventListener("submit", async (event) => {
        event.preventDefault();

        const id = document.getElementById("seminarId").value;

        const data = {
            title: document.getElementById("seminarTitle").value.trim(),

            description:
                document.getElementById("seminarDescription").value.trim(),

            venue:
                document.getElementById("seminarVenue").value.trim(),

            seminar_date:
                document.getElementById("seminarDate").value,

            status:
                document.getElementById("seminarStatus").value
        };

        const submitButton = form.querySelector('[type="submit"]');

        submitButton.disabled = true;

        try {
            const result = await apiRequest(
                id ? `/api/seminars/${id}` : "/api/seminars",
                id ? "PUT" : "POST",
                data
            );

            modal.close();

            if (await loadSeminars()) {
                showMessage(message, result.message, "success");
            }

        } catch (error) {
            showMessage(formMessage, error.message, "error");

        } finally {
            submitButton.disabled = false;
        }
    });

    // DELETE

    async function deleteSeminar(seminar) {
        const confirmed = window.confirm(
            `Delete "${seminar.title}"?`
        );

        if (!confirmed) {
            return;
        }

        try {
            const result = await apiRequest(
                `/api/seminars/${seminar.id}`,
                "DELETE"
            );

            if (await loadSeminars()) {
                showMessage(message, result.message, "success");
            }

        } catch (error) {
            showMessage(message, error.message, "error");
        }
    }

    // Button interactions

    document.getElementById("addSeminarButton")
        .addEventListener("click", openAddModal);

    document.getElementById("cancelSeminarButton")
        .addEventListener("click", () => {
            modal.close();
        });

    // Search functionality

    search.addEventListener("input", renderSeminars);

    // Initial loading

    loadSeminars();

})();
