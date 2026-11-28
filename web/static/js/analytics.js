document.addEventListener("DOMContentLoaded", () => {
    const source = document.getElementById("chart-data");

    if (!source) return;

    if (typeof Chart === "undefined") {
        document.querySelectorAll(".chart-container")
            .forEach(container => {
                container.textContent = "Chart library unavailable.";
            });

        return;
    }

    const data = JSON.parse(source.textContent);

    const teal = "#0F766E";
    const grid = "#E2E8F0";
    const muted = "#64748B";

    Chart.defaults.font.family =
        '"Plus Jakarta Sans", "Segoe UI", sans-serif';

    Chart.defaults.color = muted;

    function createChart(id, rows, labelKey, valueKey, type, currency = false) {
        const canvas = document.getElementById(id);

        if (!canvas) return;

        const horizontal = type === "horizontal";
        const line = type === "line";

        const format = value => currency
            ? Number(value).toLocaleString("en-GB", {
                style: "currency",
                currency: "GBP"
            })
            : Number(value).toLocaleString("en-GB");

        const fullLabels = rows.map(row => row[labelKey]);

        const labels = fullLabels.map(label => {
            const text = String(label);

            return text.length > 30
                ? text.slice(0, 28) + "..."
                : text;
        });

        const values = rows.map(row => Number(row[valueKey]));

        new Chart(canvas, {
            type: line ? "line" : "bar",

            data: {
                labels,

                datasets: [{
                    data: values,
                    label: currency ? "Sales Value" : "Transactions",
                    backgroundColor: line ? "#0F766E12" : teal,
                    borderColor: teal,
                    borderWidth: line ? 2 : 0,
                    borderRadius: 3,
                    pointRadius: line ? 3 : 0,
                    tension: 0.2,
                    fill: line,
                    maxBarThickness: 34,

                    ...(line ? {
                        segment: {
                            borderDash: context =>
                                context.p1DataIndex === values.length - 1
                                    ? [5, 5]
                                    : undefined
                        }
                    } : {})
                }]
            },

            options: {
                responsive: true,
                maintainAspectRatio: false,
                indexAxis: horizontal ? "y" : "x",

                interaction: {
                    intersect: false,
                    mode: "nearest"
                },

                plugins: {
                    legend: {
                        display: false
                    },

                    tooltip: {
                        callbacks: {
                            title: items =>
                                fullLabels[items[0].dataIndex],

                            label: context =>
                                format(context.raw)
                        }
                    }
                },

                scales: {
                    x: {
                        beginAtZero: horizontal,

                        grid: {
                            color: grid,
                            display: horizontal
                        },

                        ticks: horizontal
                            ? { callback: value => format(value) }
                            : { autoSkip: false, maxRotation: 45 }
                    },

                    y: {
                        beginAtZero: !horizontal,

                        grid: {
                            color: grid,
                            display: !horizontal
                        },

                        ticks: horizontal
                            ? { font: { size: 10 } }
                            : { callback: value => format(value) }
                    }
                }
            }
        });
    }

    if (data.monthly) {
        createChart(
            "monthly-chart",
            data.monthly,
            "month",
            "transactions",
            "line"
        );
    }

    if (data.products) {
        createChart(
            "products-chart",
            data.products,
            "StockCode",
            "transaction_count",
            "horizontal"
        );
    }

    if (data.sections) {
        data.sections.forEach(section => {
            createChart(
                "chart-" + section.id,
                section.limit
                    ? section.rows.slice(0, section.limit)
                    : section.rows,
                section.label,
                section.value,
                section.type,
                Boolean(section.currency)
            );
        });
    }
});
