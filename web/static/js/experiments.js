document.addEventListener('DOMContentLoaded', () => {
    const source = document.getElementById('experiment-chart-data');
    if (!source) return;
    if (typeof Chart === 'undefined') {
        document.querySelectorAll('.chart-container').forEach(el => el.textContent = 'Chart library unavailable.');
        return;
    }
    const data = JSON.parse(source.textContent);
    Chart.defaults.font.family = '"Plus Jakarta Sans", "Segoe UI", sans-serif';
    Chart.defaults.color = '#64748B';
    const series = (label, values, color) => ({label, data: values, backgroundColor: color, borderColor: color, borderWidth: 2, borderRadius: 3, pointRadius: 4, tension: 0});
    function draw(id, labels, datasets, type, seconds = false) {
        const canvas = document.getElementById(id);
        if (!canvas) return;
        new Chart(canvas, {type, data: {labels, datasets}, options: {
            responsive: true, maintainAspectRatio: false,
            interaction: {mode: 'index', intersect: false},
            plugins: {legend: {display: datasets.length > 1}, tooltip: {callbacks: {label: c => `${c.dataset.label}: ${seconds ? Number(c.raw).toFixed(4) + ' s' : Number(c.raw).toLocaleString('en-GB')}`}}},
            scales: {x: {grid: {display: false}}, y: {beginAtZero: true, title: {display: true, text: seconds ? 'Seconds' : 'Count'}, ticks: seconds ? {} : {precision: 0}, grid: {color: '#E2E8F0'}}}
        }});
    }
    draw('support-count', data.support.labels, [series('Itemsets', data.support.itemsets, '#0F766E'), series('Rules', data.support.rules, '#2563EB')], 'bar');
    draw('support-time', data.support.labels, [series('Median runtime', data.support.time, '#0F766E')], 'line', true);
    draw('confidence-count', data.confidence.labels, [series('Rules', data.confidence.rules, '#0F766E')], 'bar');
    draw('scale-time', data.scale.labels, [series('Median runtime', data.scale.time, '#0F766E')], 'line', true);
});
