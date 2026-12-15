const API_BASE_URL = `http://${window.location.hostname || "127.0.0.1"}:5001/api`;
const $ = id => document.getElementById(id);
let products = [];

function escapeHTML(value) {
    return String(value ?? "").replace(/[&<>"']/g, character => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#039;"
    })[character]);
}

function showMessage(message, type = "success") {
    let box = $("productMessage");
    if (!box) {
        box = document.createElement("div");
        box.id = "productMessage";
        box.className = "message";
        document.querySelector(".content").prepend(box);
    }
    box.textContent = message;
    box.className = `message ${type}`;
}

async function api(path, options = {}) {
    const response = await fetch(`${API_BASE_URL}${path}`, {
        ...options,
        headers: {
            "Content-Type": "application/json",
            ...(options.headers || {})
        }
    });
    if (!response.ok) {
        let detail = `Request failed (${response.status})`;
        try {
            const body = await response.json();
            detail = body.message || body.error || detail;
        } catch {
            // Preserve the HTTP status when the server does not return JSON.
        }
        throw new Error(detail);
    }
    return response.json();
}

function renderProducts() {
    const search = $("searchProduct").value.trim().toLowerCase();
    const category = $("categoryFilter").value;
    const filtered = products.filter(product => {
        const matchesSearch = `${product.name || ""} ${product.barcode || ""}`
            .toLowerCase().includes(search);
        return matchesSearch && (!category || product.category === category);
    });

    $("productCount").textContent = products.length;
    $("stockCount").textContent = products.reduce(
        (total, product) => total + Number(product.quantity || 0), 0
    );
    $("lowStockProducts").textContent = products.filter(
        product => Number(product.quantity || 0) <= 5
    ).length;
    $("productsTable").innerHTML = filtered.length
        ? filtered.map(product => `
            <tr>
                <td>${escapeHTML(product.barcode)}</td>
                <td><strong>${escapeHTML(product.name)}</strong></td>
                <td><span class="category-badge">${escapeHTML(product.category || "Uncategorized")}</span></td>
                <td>${new Intl.NumberFormat("en-RW").format(Number(product.price) || 0)}</td>
                <td>${Number(product.quantity || 0)}</td>
            </tr>
        `).join("")
        : '<tr><td colspan="5" class="empty-state">No products found.</td></tr>';
}

function closeModal() {
    $("productModal").classList.remove("show");
}

async function loadBranches() {
    const select = $("productBranch");
    try {
        const branches = await api("/branches/");
        select.innerHTML = '<option value="">Select branch</option>' +
            branches.map(branch =>
                `<option value="${escapeHTML(branch.id)}">${escapeHTML(branch.name)} — ${escapeHTML(branch.location)}</option>`
            ).join("");
    } catch (error) {
        select.innerHTML = '<option value="">Branches unavailable</option>';
        showMessage(`Branches could not be loaded: ${error.message}`, "error");
    }
}

async function loadProducts() {
    try {
        const data = await api("/products/");
        products = Array.isArray(data) ? data : [];
        renderProducts();
    } catch (error) {
        $("productsTable").innerHTML =
            '<tr><td colspan="5" class="empty-state">Products could not be loaded from the API.</td></tr>';
        showMessage(`Products could not be loaded: ${error.message}`, "error");
    }
}

function openModal() {
    $("productForm").reset();
    $("productModal").classList.add("show");
}

$("addProductBtn").addEventListener("click", openModal);
$("closeModal").addEventListener("click", closeModal);
$("cancelProduct").addEventListener("click", closeModal);
$("searchProduct").addEventListener("input", renderProducts);
$("categoryFilter").addEventListener("change", renderProducts);

$("productForm").addEventListener("submit", async event => {
    event.preventDefault();
    const payload = {
        name: $("productName").value.trim(),
        barcode: $("productBarcode").value.trim(),
        category: $("productCategory").value,
        price: Number($("productPrice").value),
        quantity: Number($("productStock").value),
        branch_id: Number($("productBranch").value)
    };
    try {
        await api("/products/", {
            method: "POST",
            body: JSON.stringify(payload)
        });
        closeModal();
        showMessage("Product added successfully.");
        await loadProducts();
    } catch (error) {
        showMessage(`Product could not be saved: ${error.message}`, "error");
    }
});

$("currentDate").textContent = new Date().toLocaleDateString("en-GB", {
    weekday: "short",
    day: "numeric",
    month: "short",
    year: "numeric"
});

loadBranches();
loadProducts();
if (window.lucide) lucide.createIcons();
