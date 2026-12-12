// CertiFlow Dashboard Interactions

const sidebar = document.getElementById("sidebar");
const menuButton = document.getElementById("menuButton");
const themeButton = document.getElementById("themeButton");
const csvFile = document.getElementById("csvFile");
const uploadZone = document.getElementById("uploadZone");
const fileStatus = document.getElementById("fileStatus");

// Light and dark mode

function applyTheme(isDark) {
    document.body.classList.toggle("dark", isDark);

    themeButton.textContent = isDark ? "\u2600" : "\u263D";
    themeButton.setAttribute("aria-pressed", String(isDark));
    themeButton.setAttribute(
        "aria-label",
        isDark ? "Switch to light mode" : "Switch to dark mode"
    );
}

applyTheme(localStorage.getItem("certiflow-theme") === "dark");

themeButton.addEventListener("click", () => {
    const isDark = !document.body.classList.contains("dark");

    applyTheme(isDark);

    localStorage.setItem(
        "certiflow-theme",
        isDark ? "dark" : "light"
    );
});

// Responsive mobile sidebar

function closeSidebar() {
    sidebar.classList.remove("open");
    menuButton.setAttribute("aria-expanded", "false");
}

menuButton.addEventListener("click", () => {
    const isOpen = sidebar.classList.toggle("open");

    menuButton.setAttribute("aria-expanded", String(isOpen));
});

document.addEventListener("click", (event) => {
    if (
        !sidebar.contains(event.target) &&
        !menuButton.contains(event.target)
    ) {
        closeSidebar();
    }
});

document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") {
        closeSidebar();
    }
});

// Page-based workspace navigation

const navLinks = Array.from(
    document.querySelectorAll('.nav-link[href^="#"]')
);

const workspacePages = Array.from(
    document.querySelectorAll("[data-workspace-page]")
);

const workspaceBreadcrumb = document.getElementById(
    "workspaceBreadcrumb"
);

function showWorkspacePage() {

    const requestedPage = window.location.hash.slice(1);

    const availablePage = workspacePages.find(
        page => page.id === requestedPage
    );

    const selectedPage = availablePage
        ? availablePage.id
        : "dashboard";

    workspacePages.forEach(page => {

        page.hidden = page.id !== selectedPage;

    });

    let pageTitle = "Dashboard";

    navLinks.forEach(link => {

        const isActive =
            link.getAttribute("href") === "#" + selectedPage;

        link.classList.toggle("active", isActive);

        if (isActive) {

            link.setAttribute("aria-current", "page");

            pageTitle = link.textContent.trim();

        } else {

            link.removeAttribute("aria-current");

        }

    });

    if (workspaceBreadcrumb) {

        workspaceBreadcrumb.textContent =
            "Workspace / " + pageTitle;

    }

    document.title = "CertiFlow | " + pageTitle;

    closeSidebar();

    window.scrollTo({
        top: 0,
        left: 0,
        behavior: "instant"
    });

    if (selectedPage === "dashboard") {

        loadDashboardStats();

    }

}

navLinks.forEach(link => {

    link.addEventListener("click", event => {

        event.preventDefault();

        const target = link.getAttribute("href");

        if (window.location.hash === target) {

            showWorkspacePage();

        } else {

            window.location.hash = target;

        }

    });

});

window.addEventListener(
    "hashchange",
    showWorkspacePage
);

showWorkspacePage();

// CSV file selection and validation

const MAX_FILE_SIZE = 10 * 1024 * 1024;

function validateFile(file) {
    fileStatus.classList.remove("error");

    if (!file) {
        fileStatus.textContent = "No file selected";
        return false;
    }

    if (!file.name.toLowerCase().endsWith(".csv")) {
        fileStatus.textContent =
            "Invalid file type. Please select a CSV file.";

        fileStatus.classList.add("error");
        csvFile.value = "";
        return false;
    }

    if (file.size === 0) {
        fileStatus.textContent = "The selected CSV file is empty.";

        fileStatus.classList.add("error");
        csvFile.value = "";
        return false;
    }

    if (file.size > MAX_FILE_SIZE) {
        fileStatus.textContent =
            "File exceeds the maximum size of 10 MB.";

        fileStatus.classList.add("error");
        csvFile.value = "";
        return false;
    }

    const fileSize = (file.size / 1024).toFixed(2);

    fileStatus.textContent =
        `Selected: ${file.name} (${fileSize} KB). ` +
        "Ready for server-side validation.";

    return true;
}

// Enable CSV interactions only when the elements exist.
// Participants do not have access to the CSV upload section.

if (csvFile && uploadZone && fileStatus) {

    csvFile.addEventListener("change", () => {
        validateFile(csvFile.files[0]);
    });

    // Drag and drop

    uploadZone.addEventListener("dragover", (event) => {
        event.preventDefault();
        uploadZone.classList.add("dragover");
    });

    uploadZone.addEventListener("dragleave", () => {
        uploadZone.classList.remove("dragover");
    });

    uploadZone.addEventListener("drop", (event) => {
        event.preventDefault();
        uploadZone.classList.remove("dragover");

        const file = event.dataTransfer.files[0];

        if (validateFile(file)) {
            const transfer = new DataTransfer();
            transfer.items.add(file);
            csvFile.files = transfer.files;
        }
    });

}

// Load actual dashboard statistics

async function loadDashboardStats() {
    const fields = {
        participantCount: "participants",
        certificateCount: "certificates",
        emailCount: "emails_sent",
        pendingCount: "pending_delivery"
    };

    try {
        const response = await fetch("/api/dashboard/stats", {
            cache: "no-store"
        });

        if (response.status === 401) {
            window.location.href = "/login";
            return;
        }

        if (!response.ok) {
            throw new Error("Unable to load dashboard statistics.");
        }

        const data = await response.json();

        for (const [elementId, dataKey] of Object.entries(fields)) {
            document.getElementById(elementId).textContent =
                data[dataKey];
        }

    } catch (error) {
        console.error("Dashboard statistics error:", error);

        for (const elementId of Object.keys(fields)) {
            document.getElementById(elementId).textContent = "--";
        }
    }
}
