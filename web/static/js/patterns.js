document.addEventListener("DOMContentLoaded", () => {
    const tbody = document.getElementById("pattern-rows");

    if (!tbody) return;

    const get = id => document.getElementById(id);

    const rows = Array.from(
        tbody.querySelectorAll("[data-pattern-row]")
    );

    const search = get("pattern-search");
    const sizeFilter = get("size-filter");
    const supportFilter = get("support-filter");
    const confidenceFilter = get("confidence-filter");
    const liftFilter = get("lift-filter");
    const sort = get("pattern-sort");
    const pageSize = get("page-size");

    const searchIndex = new Map(
        rows.map(row => [
            row,
            Array.from(row.querySelectorAll(".product-entry"), entry => entry.textContent).join(" ").toLowerCase().replace(/\s+/g, " ")
        ])
    );

    let currentPage = 1;

    function numeric(element) {
        return Number(element?.value || 0);
    }

    function render() {
        const keywords = search.value
            .trim()
            .toLowerCase()
            .split(/\s+/)
            .filter(Boolean);

        const filtered = rows.filter(row => {
            const data = row.dataset;
            const text = searchIndex.get(row);

            return (
                keywords.every(word => text.includes(word)) &&
                (!sizeFilter?.value || data.size === sizeFilter.value) &&
                Number(data.support) * 100 >= numeric(supportFilter) &&
                Number(data.confidence) * 100 >= numeric(confidenceFilter) &&
                Number(data.lift) >= numeric(liftFilter)
            );
        });

        filtered.sort((a, b) =>
            Number(b.dataset[sort.value]) -
            Number(a.dataset[sort.value])
        );

        const limit = Number(pageSize.value);
        const totalPages = Math.max(1, Math.ceil(filtered.length / limit));

        currentPage = Math.min(
            Math.max(currentPage, 1),
            totalPages
        );

        const start = (currentPage - 1) * limit;
        const end = Math.min(start + limit, filtered.length);

        rows.forEach(row => {
            row.hidden = true;
        });

        filtered.slice(start, end).forEach((row, index) => {
            row.hidden = false;

            row.querySelector(".row-number").textContent =
                start + index + 1;

            tbody.appendChild(row);
        });

        get("result-count").textContent = filtered.length
            ? `Showing ${start + 1}-${end} of ${filtered.length} results`
            : "Showing 0 results";

        get("page-indicator").textContent =
            `${currentPage} / ${totalPages}`;

        get("empty-results").hidden = filtered.length > 0;

        get("previous-page").disabled = currentPage === 1;

        get("next-page").disabled =
            currentPage === totalPages;
    }

    [
        search,
        sizeFilter,
        supportFilter,
        confidenceFilter,
        liftFilter,
        sort,
        pageSize
    ].filter(Boolean).forEach(element => {

        element.addEventListener("input", () => {
            currentPage = 1;
            render();
        });
    });

    get("previous-page").addEventListener("click", () => {
        currentPage--;
        render();
    });

    get("next-page").addEventListener("click", () => {
        currentPage++;
        render();
    });

    get("reset-filters").addEventListener("click", () => {
        search.value = "";

        if (sizeFilter) sizeFilter.value = "";

        supportFilter.value = 0;

        if (confidenceFilter) confidenceFilter.value = 0;
        if (liftFilter) liftFilter.value = 0;

        sort.selectedIndex = 0;
        pageSize.value = "20";

        currentPage = 1;

        render();
    });

    render();
});
