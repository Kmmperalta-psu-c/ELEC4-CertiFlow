// CertiFlow CSV Pipeline and Monitoring

(() => {

    const runButton = document.getElementById("runPipelineButton");

    if (!runButton) {
        return;
    }

    const seminarSelect = document.getElementById("pipelineSeminar");
    const fileInput = document.getElementById("csvFile");
    const message = document.getElementById("pipelineMessage");
    const resultPanel = document.getElementById("pipelineResult");
    const tableBody = document.getElementById("pipelineTableBody");
    const details = document.getElementById("pipelineDetails");
    const runStatus = document.getElementById("pipelineRunStatus");

    const csrfToken =
        document.getElementById("pipelineCsrfToken").value;

    const stages = [
        "acquire",
        "validate",
        "clean",
        "process",
        "store",
        "serve"
    ];

    function showMessage(text, type = "") {

        message.textContent = text;
        message.className = type;

    }

    async function apiRequest(url, options = {}) {

        const response = await fetch(url, {
            cache: "no-store",
            ...options
        });

        if (response.status === 401) {
            window.location.href = "/login";
            throw new Error("Please sign in again.");
        }

        if (response.status === 413) {
            throw new Error("The uploaded request is too large.");
        }

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.error || "Request failed.");
        }

        return result;

    }

    // Load actual seminar records

    async function loadSeminars() {

        try {

            const selected = seminarSelect.value;

            const seminars = await apiRequest("/api/seminars");

            seminarSelect.replaceChildren();

            const placeholder = document.createElement("option");

            placeholder.value = "";
            placeholder.textContent = "Select a seminar";

            seminarSelect.appendChild(placeholder);

            seminars
                .filter(seminar => seminar.status !== "cancelled")
                .forEach(seminar => {

                    const option = document.createElement("option");

                    option.value = seminar.id;
                    option.textContent = seminar.title;

                    seminarSelect.appendChild(option);

                });

            seminarSelect.value = selected;

        } catch (error) {

            showMessage(error.message, "error");

        }

    }

    // Display recorded pipeline stages

    function updateStages(run) {

        document.querySelectorAll(".pipeline-stage")
            .forEach(element => {

                element.classList.remove(
                    "completed",
                    "running",
                    "failed"
                );

                if (!run) {
                    return;
                }

                const index =
                    stages.indexOf(element.dataset.stage);

                const current =
                    stages.indexOf(run.current_stage);

                if (run.status === "completed") {

                    element.classList.add("completed");

                } else if (index < current) {

                    element.classList.add("completed");

                } else if (index === current) {

                    if (run.status === "failed") {
                        element.classList.add("failed");
                    }

                    if (run.status === "running") {
                        element.classList.add("running");
                    }

                }

            });

        runStatus.textContent = run
            ? `Run #${run.id ?? run.run_id} — ${run.status}`
            : "No pipeline execution recorded.";

        if (run?.error_message) {
            runStatus.textContent += `: ${run.error_message}`;
        }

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

        cell.colSpan = 9;

        row.appendChild(cell);
        tableBody.appendChild(row);

    }

    // Pipeline history

    async function loadRuns() {

        try {

            const runs = await apiRequest("/api/pipeline/runs");

            tableBody.replaceChildren();

            if (runs.length === 0) {

                emptyTable("No pipeline runs found.");
                updateStages(null);

                return;

            }

            updateStages(runs[0]);

            runs.forEach(run => {

                const row = document.createElement("tr");

                row.appendChild(createCell(`#${run.id}`));
                row.appendChild(createCell(run.seminar_title));
                row.appendChild(createCell(run.source_file));
                row.appendChild(createCell(run.current_stage));
                row.appendChild(createCell(run.total_records));
                row.appendChild(createCell(run.valid_records));
                row.appendChild(createCell(run.invalid_records));

                const statusCell = document.createElement("td");
                const badge = document.createElement("span");

                badge.className = `status-badge ${run.status}`;
                badge.textContent = run.status;

                statusCell.appendChild(badge);
                row.appendChild(statusCell);

                row.appendChild(createCell(run.started_at));

                tableBody.appendChild(row);

            });

        } catch (error) {

            emptyTable("Unable to load pipeline history.");
            runStatus.textContent = error.message;

        }

    }

    // Display detailed execution results

    function showResults(result) {

        const fields = {

            pipelineTotal: "total_records",
            pipelineValid: "valid_records",
            pipelineInvalid: "invalid_records",
            pipelineDuplicates: "duplicates_removed",
            pipelineGenerated: "certificates_generated",
            pipelineSkipped: "skipped_records"

        };

        for (const [id, key] of Object.entries(fields)) {

            document.getElementById(id).textContent =
                result[key] ?? 0;

        }

        resultPanel.hidden = false;

        details.replaceChildren();

        if (result.validation_errors?.length) {

            const heading = document.createElement("h4");

            heading.textContent = "Validation Errors";

            details.appendChild(heading);

            const list = document.createElement("ul");

            result.validation_errors.forEach(record => {

                const item = document.createElement("li");

                item.textContent =
                    `Row ${record.row}: ${record.errors.join(", ")}`;

                list.appendChild(item);

            });

            details.appendChild(list);

        }

        if (result.skipped?.length) {

            const heading = document.createElement("h4");

            heading.textContent = "Skipped Records";

            details.appendChild(heading);

            const list = document.createElement("ul");

            result.skipped.forEach(record => {

                const item = document.createElement("li");

                item.textContent =
                    `${record.email}: ${record.reason}`;

                list.appendChild(item);

            });

            details.appendChild(list);

        }

    }

    // Upload CSV and execute all six stages

    runButton.addEventListener("click", async () => {

        const seminarId = seminarSelect.value;
        const file = fileInput.files[0];

        if (!seminarId) {

            showMessage("Please select a seminar.", "error");
            return;

        }

        if (!file) {

            showMessage("Please select a CSV file.", "error");
            return;

        }

        if (
            !file.name.toLowerCase().endsWith(".csv") ||
            file.size === 0 ||
            file.size > 10 * 1024 * 1024
        ) {

            showMessage("Please select a valid CSV file.", "error");
            return;

        }

        const formData = new FormData();

        formData.append("seminar_id", seminarId);
        formData.append("file", file);

        runButton.disabled = true;
        runButton.textContent = "Processing...";

        resultPanel.hidden = true;

        showMessage("Processing participant records...");

        try {

            const result = await apiRequest(
                "/api/pipeline/run",
                {
                    method: "POST",

                    headers: {
                        "X-CSRF-Token": csrfToken
                    },

                    body: formData
                }
            );

            showResults(result);

            showMessage(
                "Pipeline completed successfully.",
                "success"
            );

            await loadRuns();

            if (typeof loadDashboardStats === "function") {

                await loadDashboardStats();

            }

            // Refresh certificate records

            window.dispatchEvent(
                new Event("certiflow:certificates-updated")
            );

        } catch (error) {

            showMessage(error.message, "error");

            await loadRuns();

        } finally {

            runButton.disabled = false;
            runButton.textContent = "Run Pipeline";

        }

    });

    // Refresh history and seminar options

    document.getElementById("refreshPipelineButton")
        .addEventListener("click", () => {

            loadRuns();
            loadSeminars();

        });

    seminarSelect.addEventListener("focus", loadSeminars);

    loadSeminars();
    loadRuns();

})();
