async function checkDatabaseConnection() {
    const label = document.getElementById("database-status");
    const dot = document.getElementById("status-dot");

    if (!label || !dot) return;

    try {
        const response = await fetch("/api/health", {
            cache: "no-store"
        });

        const data = await response.json();

        if (!response.ok || data.status !== "PASS") {
            throw new Error("Database unavailable");
        }

        label.textContent = "MongoDB Connected";
        dot.className = "status-dot connected";

    } catch (error) {
        label.textContent = "MongoDB Disconnected";
        dot.className = "status-dot disconnected";
    }
}

document.addEventListener("DOMContentLoaded", checkDatabaseConnection);
