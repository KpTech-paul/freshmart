const API_BASE_URL = `http://${window.location.hostname || "127.0.0.1"}:5001/api`;
const $ = id => document.getElementById(id);
const dateElement = $("currentDate");
if (dateElement) {
    dateElement.textContent = new Date().toLocaleDateString("en-GB", {
        weekday: "short",
        day: "numeric",
        month: "short",
        year: "numeric"
    });
}

const sidebar = document.querySelector(".sidebar");
const mobileMenu = $("mobileMenu");
if (mobileMenu && sidebar) {
    mobileMenu.addEventListener("click", () => sidebar.classList.toggle("open"));
    sidebar.querySelectorAll(".nav-link").forEach(link => {
        link.addEventListener("click", () => sidebar.classList.remove("open"));
    });
}

let categoryChart;
let salesChart;
function renderCategoryChart(products) {
    const canvas = $("categoryChart");
    if (!canvas) return;

    const categories = products.reduce((counts, product) => {
        const category = product.category || "Uncategorized";
        counts[category] = (counts[category] || 0) + 1;
        return counts;
    }, {});
    const labels = Object.keys(categories);
    if (!window.Chart || !labels.length) {
        canvas.parentElement.innerHTML = `<div class="empty-state">${labels.length ? "Chart library is unavailable." : "No product categories to chart."}</div>`;
        return;
    }
    if (categoryChart) categoryChart.destroy();
    categoryChart = new Chart(canvas, {
        type: "doughnut",
        data: {
            labels,
            datasets: [{
                data: labels.map(label => categories[label]),
                backgroundColor: ["#16834a", "#438bd9", "#f2a541", "#9471d4", "#e36c76"],
                borderWidth: 0
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            cutout: "70%",
            plugins: {
                legend: {
                    position: "bottom",
                    labels: { usePointStyle: true, padding: 18, font: { size: 10 } }
                }
            }
        }
    });
}

function renderSalesChart(periods) {
    const canvas = $("salesChart");
    if (!canvas) return;
    if (!window.Chart || !periods.length) {
        canvas.parentElement.innerHTML = `<div class="empty-state">${periods.length ? "Chart library is unavailable." : "No sales in this period."}</div>`;
        return;
    }
    if (salesChart) salesChart.destroy();
    const ordered = [...periods].reverse();
    salesChart = new Chart(canvas, {
        type: "line",
        data: {
            labels: ordered.map(period => new Date(`${period.period}T00:00:00`).toLocaleDateString("en-GB", { day: "numeric", month: "short" })),
            datasets: [{
                label: "Revenue (RWF)",
                data: ordered.map(period => Number(period.revenue) || 0),
                borderColor: "#16834a",
                backgroundColor: "rgba(22, 131, 74, 0.12)",
                fill: true,
                tension: 0.35
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { display: false } },
            scales: { y: { beginAtZero: true } }
        }
    });
}

async function fetchJSON(path) {
    const response = await fetch(`${API_BASE_URL}${path}`);
    if (!response.ok) {
        let detail = `Request failed (${response.status})`;
        try {
            const body = await response.json();
            detail = body.message || body.error || detail;
        } catch {
            // Keep the HTTP status when the server does not return JSON.
        }
        throw new Error(detail);
    }
    return response.json();
}

async function loadDashboard() {
    const productsResult = fetchJSON("/products/").then(data => ({
        data: Array.isArray(data) ? data : [],
        error: null
    })).catch(error => ({ data: [], error }));
    const customersResult = fetchJSON("/customers/").then(data => ({
        data: Array.isArray(data) ? data : [],
        error: null
    })).catch(error => ({ data: [], error }));
    const summaryResult = fetchJSON("/reports/summary").then(data => ({ data, error: null }))
        .catch(error => ({ data: null, error }));
    const salesResult = fetchJSON("/sales/").then(data => ({
        data: Array.isArray(data) ? data : [],
        error: null
    })).catch(error => ({ data: [], error }));
    const [productState, customerState, summaryState, salesState] = await Promise.all([
        productsResult, customersResult, summaryResult, salesResult
    ]);

    if (productState.error) {
        $("totalProducts").textContent = "—";
        $("lowStockCount").textContent = "—";
        $("lowStockList").innerHTML = `<div class="empty-state">Products unavailable: ${productState.error.message}</div>`;
        $("categoryChart").parentElement.innerHTML =
            '<div class="empty-state">Product categories are unavailable.</div>';
    } else {
        const products = productState.data;
        const lowStock = products.filter(product =>
            Number(product.quantity || 0) <= 5
        );
        $("totalProducts").textContent = products.length.toLocaleString();
        $("lowStockCount").textContent = lowStock.length;
        $("lowStockList").innerHTML = lowStock.length
            ? lowStock.map(product => `
                <div class="stock-item">
                    <div><strong>${escapeHTML(product.name)}</strong><small>${escapeHTML(product.category || "Uncategorized")}</small></div>
                    <span class="stock-quantity">${Number(product.quantity || 0)} left</span>
                </div>
            `).join("")
            : '<div class="empty-state">No low-stock products.</div>';
        renderCategoryChart(products);
    }

    $("totalCustomers").textContent = customerState.error
        ? "—" : customerState.data.length.toLocaleString();

    if (summaryState.error) {
        $("totalRevenue").textContent = "—";
        $("totalSales").textContent = "—";
        $("salesChart").parentElement.innerHTML =
            '<div class="empty-state">Sales reporting is unavailable.</div>';
    } else {
        const summary = summaryState.data;
        $("totalRevenue").textContent = new Intl.NumberFormat("en-RW", {
            style: "currency", currency: "RWF", maximumFractionDigits: 0
        }).format(Number(summary.total_revenue) || 0);
        $("totalSales").textContent = Number(summary.total_sales || 0).toLocaleString();
        renderSalesChart(summary.periods || []);
    }

    const customers = new Map(customerState.data.map(customer => [customer.id, customer.name]));
    const recentSales = salesState.data.slice(0, 8);
    $("transactionsTable").innerHTML = salesState.error
        ? '<tr><td colspan="5" class="empty-state">Recent sales are unavailable.</td></tr>'
        : recentSales.length ? recentSales.map(sale => `
            <tr>
                <td>#${Number(sale.id)}</td>
                <td>${escapeHTML(customers.get(sale.customer_id) || "Walk-in")}</td>
                <td>${new Date(sale.sale_date).toLocaleDateString("en-GB")}</td>
                <td>${new Intl.NumberFormat("en-RW").format(Number(sale.total_amount) || 0)} RWF</td>
                <td><span class="status">Completed</span></td>
            </tr>
        `).join("")
        : '<tr><td colspan="5" class="empty-state">No sales recorded yet.</td></tr>';
}

function escapeHTML(value) {
    return String(value ?? "").replace(/[&<>"']/g, character => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#039;"
    })[character]);
}

if ($("totalProducts")) loadDashboard();
if (window.lucide) lucide.createIcons();
