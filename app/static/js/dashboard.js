
const API = {
    live: "/api/dashboard/live",
    metrics: "/api/monitoring/metrics?service=platform-api",
    history: "/api/monitoring/history?service=platform-api",
    incidents: "/api/incidents",
    check: "/api/monitoring/check"
};

const $ = (id) => document.getElementById(id);

async function fetchJSON(url, options = {}) {
    const response = await fetch(url, options);

    if (!response.ok) {
        throw new Error(`Request failed: ${response.status}`);
    }

    return response.json();
}

function formatNumber(value, suffix = "") {
    return value === null || value === undefined
        ? "--"
        : `${value}${suffix}`;
}

function formatTime(value) {
    if (!value) return "--";

    const date = new Date(value);

    if (Number.isNaN(date.getTime())) return "--";

    return date.toLocaleString();
}

function setText(id, value) {
    $(id).textContent = value;
}

function createCell(value) {
    const cell = document.createElement("td");
    cell.textContent = value ?? "--";
    return cell;
}

function createStatusBadge(status) {
    const badge = document.createElement("span");
    const safeStatus = ["healthy", "unhealthy", "open", "resolved", "investigating"]
        .includes(status) ? status : "unknown";

    badge.className = `status-pill ${safeStatus}`;
    badge.textContent = safeStatus;
    return badge;
}

function renderServices(data) {
    const table = $("servicesTable");
    table.replaceChildren();

    const services = data.services?.items || [];

    if (!services.length) {
        const row = document.createElement("tr");
        const cell = createCell("No monitoring records yet");
        cell.colSpan = 5;
        row.appendChild(cell);
        table.appendChild(row);
        return;
    }

    services.forEach((service) => {
        const row = document.createElement("tr");

        row.appendChild(createCell(service.name));

        const statusCell = document.createElement("td");
        statusCell.appendChild(createStatusBadge(service.status));
        row.appendChild(statusCell);

        row.appendChild(createCell(formatNumber(service.status_code)));
        row.appendChild(createCell(formatNumber(service.response_time_ms, " ms")));
        row.appendChild(createCell(formatTime(service.last_checked)));

        table.appendChild(row);
    });
}

function renderMetrics(metrics) {
    setText("totalChecks", formatNumber(metrics.total_checks));
    setText("healthyChecks", formatNumber(metrics.healthy_checks));
    setText("failedChecks", formatNumber(metrics.unhealthy_checks));

    setText(
        "successRate",
        formatNumber(metrics.success_rate_percent, "%")
    );

    setText(
        "avgResponse",
        formatNumber(metrics.average_response_time_ms, " ms")
    );

    setText(
        "latestResponse",
        formatNumber(metrics.latest_response_time_ms, " ms")
    );

    setText("latestCheck", formatTime(metrics.latest_timestamp));
}

function renderOverallStatus(data) {
    const services = data.services || {};
    const total = services.total || 0;
    const healthy = services.healthy || 0;
    const unhealthy = services.unhealthy || 0;

    setText("totalServices", total);
    setText("healthyServices", healthy);

    const banner = $("statusBanner");

    if (total > 0 && unhealthy === 0) {
        banner.classList.remove("unhealthy");
        setText("overallStatus", "All monitored services are healthy");
        setText("overallMessage", `${healthy} of ${total} services operational`);
    } else {
        banner.classList.add("unhealthy");

        setText(
            "overallStatus",
            total === 0 ? "Waiting for monitoring data" : "Service health issue detected"
        );

        setText(
            "overallMessage",
            total === 0
                ? "The monitoring worker has not recorded a check yet"
                : `${unhealthy} service(s) require attention`
        );
    }
}

function renderHistory(history) {
    const chart = $("historyChart");
    chart.replaceChildren();

    if (!history.length) {
        const message = document.createElement("p");
        message.textContent = "No monitoring history available yet.";
        chart.appendChild(message);
        return;
    }

    const records = history.slice(-30);
    const responseTimes = records.map(
        (record) => Number(record.response_time_ms) || 0
    );

    const maxTime = Math.max(...responseTimes, 1);

    records.forEach((record) => {
        const bar = document.createElement("div");
        const height = Math.max(
            5,
            (Number(record.response_time_ms || 0) / maxTime) * 125
        );

        bar.className = record.healthy ? "chart-bar" : "chart-bar failed";
        bar.style.height = `${height}px`;
        bar.title = `${record.healthy ? "Healthy" : "Unhealthy"} - ${record.response_time_ms ?? "--"} ms - ${formatTime(record.timestamp)}`;

        chart.appendChild(bar);
    });
}

function renderIncidents(data) {
    const table = $("incidentsTable");
    const incidents = data.incidents || [];

    table.replaceChildren();

    setText("incidentCount", `${incidents.length} INCIDENTS`);

    if (!incidents.length) {
        const row = document.createElement("tr");
        const cell = createCell("No incidents recorded");
        cell.colSpan = 5;
        cell.className = "empty-state";
        row.appendChild(cell);
        table.appendChild(row);
        return;
    }

    [...incidents].reverse().slice(0, 10).forEach((incident) => {
        const row = document.createElement("tr");

        row.appendChild(createCell(`#${incident.id}`));
        row.appendChild(createCell(incident.service));
        row.appendChild(createCell(incident.reason));

        const statusCell = document.createElement("td");
        statusCell.appendChild(createStatusBadge(incident.status));
        row.appendChild(statusCell);

        row.appendChild(createCell(formatTime(incident.created_at)));

        table.appendChild(row);
    });
}

async function loadDashboard() {
    try {
        const [live, metrics, history, incidents] = await Promise.all([
            fetchJSON(API.live),
            fetchJSON(API.metrics),
            fetchJSON(API.history),
            fetchJSON(API.incidents)
        ]);

        renderOverallStatus(live);
        renderServices(live);
        renderMetrics(metrics.metrics);
        renderHistory(history.history || []);
        renderIncidents(incidents);

        setText("lastUpdated", `Last updated: ${new Date().toLocaleTimeString()}`);
    } catch (error) {
        console.error("Dashboard loading failed:", error);
        setText("overallStatus", "Unable to load monitoring data");
        setText("overallMessage", "Check that the Flask API and monitoring service are running.");
    }
}

async function runHealthCheck() {
    const button = $("checkButton");

    button.disabled = true;
    button.textContent = "Running check...";

    try {
        await fetchJSON(API.check, { method: "POST" });
        await loadDashboard();
    } catch (error) {
        console.error("Health check failed:", error);
        alert("Unable to run health check. Check the backend logs.");
    } finally {
        button.disabled = false;
        button.textContent = "↻ Run Health Check";
    }
}

$("checkButton").addEventListener("click", runHealthCheck);

// Initial dashboard load
loadDashboard();

// Refresh live data every 30 seconds
setInterval(loadDashboard, 30000);
