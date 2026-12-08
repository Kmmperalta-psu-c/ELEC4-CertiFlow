// CertiFlow Participant Management

(() => {
    const tableBody = document.getElementById("participantTableBody");

    if (!tableBody) {
        return;
    }

    const modal = document.getElementById("participantModal");
    const form = document.getElementById("participantForm");
    const search = document.getElementById("participantSearch");
    const message = document.getElementById("participantMessage");
    const formMessage = document.getElementById("participantFormMessage");
    const seminarSelect = document.getElementById("participantSeminar");

    const csrfToken =
        document.getElementById("participantCsrfToken").value;

    let participants = [];

    // Feedback messages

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

    // Load available seminars

    async function loadSeminarOptions(selectedId = "") {
        const seminars = await apiRequest("/api/seminars");

        seminarSelect.replaceChildren();

        const placeholder = document.createElement("option");

        placeholder.value = "";
        placeholder.textContent = "Select seminar";

        seminarSelect.appendChild(placeholder);

        seminars.forEach((seminar) => {
            const option = document.createElement("option");

            option.value = seminar.id;
            option.textContent = seminar.title;

            seminarSelect.appendChild(option);
        });

        seminarSelect.value = String(selectedId);
    }

    // Create safe table cells

    function createCell(value) {
        const cell = document.createElement("td");

        cell.textContent = value ?? "";

        return cell;
    }

    // Display and search participants

    function renderParticipants() {
        const keyword = search.value.trim().toLowerCase();

        const filtered = participants.filter((participant) => {
            return [
                participant.full_name,
                participant.email,
                participant.organization,
                participant.seminar_title,
                participant.attendance_status
            ].some((value) =>
                String(value ?? "").toLowerCase().includes(keyword)
            );
        });

        tableBody.replaceChildren();

        if (filtered.length === 0) {
            const row = document.createElement("tr");
            const cell = createCell("No participants found.");

            cell.colSpan = 6;

            row.appendChild(cell);
            tableBody.appendChild(row);

            return;
        }

        filtered.forEach((participant) => {
            const row = document.createElement("tr");

            row.appendChild(
                createCell(participant.full_name)
            );

            row.appendChild(
                createCell(participant.email)
            );

            row.appendChild(
                createCell(participant.organization)
            );

            row.appendChild(
                createCell(participant.seminar_title)
            );

            // Attendance status

            const statusCell = document.createElement("td");
            const badge = document.createElement("span");

            badge.className =
                "status-badge " + participant.attendance_status;

            badge.textContent =
                participant.attendance_status;

            statusCell.appendChild(badge);
            row.appendChild(statusCell);

            // Action buttons

            const actionCell = document.createElement("td");
            const actions = document.createElement("div");

            actions.className = "action-buttons";

            const editButton = document.createElement("button");

            editButton.type = "button";
            editButton.className = "edit-button";
            editButton.textContent = "Edit";

            editButton.addEventListener("click", () => {
                openEditModal(participant);
            });

            const deleteButton = document.createElement("button");

            deleteButton.type = "button";
            deleteButton.className = "delete-button";
            deleteButton.textContent = "Delete";

            deleteButton.addEventListener("click", () => {
                deleteParticipant(participant);
            });

            actions.append(editButton, deleteButton);

            actionCell.appendChild(actions);
            row.appendChild(actionCell);

            tableBody.appendChild(row);
        });
    }

    // READ

    async function loadParticipants() {
        try {
            participants = await apiRequest("/api/participants");

            renderParticipants();

            return true;

        } catch (error) {
            tableBody.replaceChildren();

            const row = document.createElement("tr");
            const cell = createCell("Unable to load participants.");

            cell.colSpan = 6;

            row.appendChild(cell);
            tableBody.appendChild(row);

            showMessage(message, error.message, "error");

            return false;
        }
    }

    // Add Participant modal

    async function openAddModal() {
        try {
            form.reset();

            document.getElementById("participantId").value = "";

            document.getElementById(
                "participantModalTitle"
            ).textContent = "Add Participant";

            showMessage(formMessage, "");

            await loadSeminarOptions();

            if (!modal.open) {
                modal.showModal();
            }

        } catch (error) {
            showMessage(message, error.message, "error");
        }
    }

    // Edit Participant modal

    async function openEditModal(participant) {
        try {
            document.getElementById(
                "participantModalTitle"
            ).textContent = "Edit Participant";

            document.getElementById("participantId").value =
                participant.id;

            document.getElementById("participantName").value =
                participant.full_name;

            document.getElementById("participantEmail").value =
                participant.email;

            document.getElementById("participantOrganization").value =
                participant.organization || "";

            document.getElementById("participantAttendance").value =
                participant.attendance_status;

            await loadSeminarOptions(participant.seminar_id);

            showMessage(formMessage, "");

            if (!modal.open) {
                modal.showModal();
            }

        } catch (error) {
            showMessage(message, error.message, "error");
        }
    }

    // CREATE and UPDATE

    form.addEventListener("submit", async (event) => {
        event.preventDefault();

        const id =
            document.getElementById("participantId").value;

        const data = {
            seminar_id: Number(seminarSelect.value),

            full_name:
                document.getElementById("participantName").value.trim(),

            email:
                document.getElementById("participantEmail").value.trim(),

            organization:
                document.getElementById(
                    "participantOrganization"
                ).value.trim(),

            attendance_status:
                document.getElementById("participantAttendance").value
        };

        const submitButton = form.querySelector('[type="submit"]');

        submitButton.disabled = true;

        try {
            const result = await apiRequest(
                id ? `/api/participants/${id}` : "/api/participants",
                id ? "PUT" : "POST",
                data
            );

            modal.close();

            if (await loadParticipants()) {
                showMessage(message, result.message, "success");
            }

            if (typeof loadDashboardStats === "function") {
                await loadDashboardStats();
            }

        } catch (error) {
            showMessage(formMessage, error.message, "error");

        } finally {
            submitButton.disabled = false;
        }
    });

    // DELETE

    async function deleteParticipant(participant) {
        const confirmed = window.confirm(
            `Delete "${participant.full_name}"?`
        );

        if (!confirmed) {
            return;
        }

        try {
            const result = await apiRequest(
                `/api/participants/${participant.id}`,
                "DELETE"
            );

            if (await loadParticipants()) {
                showMessage(message, result.message, "success");
            }

            if (typeof loadDashboardStats === "function") {
                await loadDashboardStats();
            }

        } catch (error) {
            showMessage(message, error.message, "error");
        }
    }

    // Button interactions

    document.getElementById("addParticipantButton")
        .addEventListener("click", openAddModal);

    document.getElementById("cancelParticipantButton")
        .addEventListener("click", () => {
            modal.close();
        });

    // Search functionality

    search.addEventListener("input", renderParticipants);

    // Initial loading

    loadParticipants();

})();
