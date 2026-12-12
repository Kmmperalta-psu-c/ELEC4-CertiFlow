// CertiFlow User Management

(() => {

    const panel = document.getElementById("userManagement");

    // Only administrators have access to this module.

    if (!panel) return;

    const get = id => document.getElementById(id);

    const csrfToken = get("userCsrfToken").value;
    const userModal = get("userModal");
    const userForm = get("userForm");
    const tableBody = get("userTableBody");

    const search = get("userSearch");
    const roleFilter = get("userRoleFilter");
    const statusFilter = get("userStatusFilter");

    let users = [];
    let saving = false;
    let loading = false;


    // Display feedback messages

    function showMessage(message, type = "success",
                         target = "userMessage") {

        const element = get(target);

        element.textContent = message;
        element.className = type;

    }


    // API requests

    async function requestAPI(url, options = {}) {

        const response = await fetch(url, {

            ...options,

            cache: "no-store",

            headers: {
                "Content-Type": "application/json",
                "X-CSRF-Token": csrfToken,
                ...(options.headers || {})
            }

        });

        if (response.status === 401) {

            window.location.href = "/login";

            throw new Error("Your session has expired.");

        }

        const data = await response.json().catch(() => ({}));

        if (!response.ok) {

            throw new Error(
                data.error || "Unable to complete request."
            );

        }

        return data;

    }


    // Update user statistics

    function updateStatistics() {

        get("totalUsers").textContent = users.length;

        get("totalAdmins").textContent = users.filter(
            user => user.role === "admin"
        ).length;

        get("totalOrganizers").textContent = users.filter(
            user => user.role === "organizer"
        ).length;

        get("totalParticipantUsers").textContent = users.filter(
            user => user.role === "participant"
        ).length;

    }


    // Safely create table cells

    function createCell(row, value) {

        const cell = document.createElement("td");

        cell.textContent = value ?? "";

        row.appendChild(cell);

        return cell;

    }


    // Display user accounts

    function renderUsers() {

        const keyword = search.value.trim().toLowerCase();

        const filtered = users.filter(user => {

            const matchesSearch = (
                user.full_name.toLowerCase().includes(keyword) ||
                user.email.toLowerCase().includes(keyword)
            );

            const matchesRole = (
                roleFilter.value === "all" ||
                user.role === roleFilter.value
            );

            const status = user.is_active
                ? "active"
                : "inactive";

            const matchesStatus = (
                statusFilter.value === "all" ||
                status === statusFilter.value
            );

            return (
                matchesSearch &&
                matchesRole &&
                matchesStatus
            );

        });

        tableBody.replaceChildren();

        if (filtered.length === 0) {

            const row = document.createElement("tr");

            const cell = createCell(
                row,
                "No matching user accounts found."
            );

            cell.colSpan = 6;

            tableBody.appendChild(row);

            return;

        }

        filtered.forEach(user => {

            const row = document.createElement("tr");

            createCell(row, user.full_name);
            createCell(row, user.email);

            const roleName = {
                admin: "Administrator",
                organizer: "Organizer",
                participant: "Participant"
            };

            createCell(
                row,
                roleName[user.role] || user.role
            );

            // Account status badge

            const statusCell = createCell(row, "");

            const badge = document.createElement("span");

            badge.className = user.is_active
                ? "status-badge completed"
                : "status-badge cancelled";

            badge.textContent = user.is_active
                ? "Active"
                : "Inactive";

            statusCell.appendChild(badge);

            createCell(row, user.created_at || "—");

            const actionCell = createCell(row, "");

            // Protect administrator accounts

            if (user.role === "admin") {

                actionCell.textContent = "Protected";

            } else {

                const button = document.createElement("button");

                button.type = "button";

                button.className = user.is_active
                    ? "delete-button"
                    : "edit-button";

                button.textContent = user.is_active
                    ? "Deactivate"
                    : "Activate";

                button.addEventListener("click", () => {

                    changeAccountStatus(user, button);

                });

                actionCell.appendChild(button);

            }

            tableBody.appendChild(row);

        });

    }


    // Retrieve users from the database

    async function loadUsers() {

        if (loading) return;

        loading = true;

        get("refreshUsersButton").disabled = true;

        try {

            const data = await requestAPI("/api/users");

            users = data.users || [];

            updateStatistics();
            renderUsers();

        } catch (error) {

            showMessage(error.message, "error");

        } finally {

            loading = false;

            get("refreshUsersButton").disabled = false;

        }

    }


    // Open Add User modal

    get("addUserButton").addEventListener("click", () => {

        userForm.reset();

        get("newUserPassword").type = "password";
        get("confirmUserPassword").type = "password";

        get("userFormMessage").textContent = "";

        userModal.showModal();

        get("newUserName").focus();

    });


    // Close modal

    get("cancelUserButton").addEventListener("click", () => {

        if (!saving) userModal.close();

    });

    userModal.addEventListener("cancel", event => {

        if (saving) event.preventDefault();

    });

    userModal.addEventListener("close", () => {

        userForm.reset();

        get("newUserPassword").type = "password";
        get("confirmUserPassword").type = "password";

        get("userFormMessage").textContent = "";

    });


    // Show or hide password

    get("showUserPassword").addEventListener("change", event => {

        const type = event.target.checked
            ? "text"
            : "password";

        get("newUserPassword").type = type;

        get("confirmUserPassword").type = type;

    });


    // Create a new account

    userForm.addEventListener("submit", async event => {

        event.preventDefault();

        if (saving) return;

        const password = get("newUserPassword").value;

        const confirmation = get("confirmUserPassword").value;

        if (password !== confirmation) {

            showMessage(
                "Passwords do not match.",
                "error",
                "userFormMessage"
            );

            return;

        }

        const data = {

            full_name: get("newUserName").value.trim(),

            email: get("newUserEmail").value.trim(),

            role: get("newUserRole").value,

            password: password

        };

        const saveButton = get("saveUserButton");

        saving = true;

        saveButton.disabled = true;

        saveButton.textContent = "Creating account...";

        get("cancelUserButton").disabled = true;

        try {

            const result = await requestAPI("/api/users", {

                method: "POST",

                body: JSON.stringify(data)

            });

            userModal.close();

            userForm.reset();

            search.value = "";
            roleFilter.value = "all";
            statusFilter.value = "all";

            showMessage(result.message);

            await loadUsers();

        } catch (error) {

            showMessage(
                error.message,
                "error",
                "userFormMessage"
            );

        } finally {

            saving = false;

            saveButton.disabled = false;

            saveButton.textContent = "Create Account";

            get("cancelUserButton").disabled = false;

        }

    });


    // Activate or deactivate account

    async function changeAccountStatus(user, button) {

        const nextStatus = !Boolean(user.is_active);

        const action = nextStatus
            ? "activate"
            : "deactivate";

        const confirmed = window.confirm(
            `Are you sure you want to ${action} ` +
            `${user.full_name}'s account?`
        );

        if (!confirmed) return;

        button.disabled = true;

        try {

            const result = await requestAPI(
                `/api/users/${user.id}/status`,
                {

                    method: "PATCH",

                    body: JSON.stringify({
                        is_active: nextStatus
                    })

                }
            );

            showMessage(result.message);

            await loadUsers();

        } catch (error) {

            showMessage(error.message, "error");

        } finally {

            button.disabled = false;

        }

    }


    // Search and filters

    search.addEventListener("input", renderUsers);

    roleFilter.addEventListener("change", renderUsers);

    statusFilter.addEventListener("change", renderUsers);


    // Refresh button

    get("refreshUsersButton").addEventListener(
        "click",
        loadUsers
    );


    // Load accounts when opening User Management

    window.addEventListener("hashchange", () => {

        if (window.location.hash === "#userManagement") {

            loadUsers();

        }

    });

    if (window.location.hash === "#userManagement") {

        loadUsers();

    }

})();
