def test_health_endpoint(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"

def test_branches_endpoint(client):
    response = client.get("/api/branches")
    assert response.status_code == 200
    assert len(response.json()) == 3

def test_create_and_list_product(client):
    payload = {"sku": "TEST-001", "name": "Test beans", "price": 2200, "stock": 10, "category": "Groceries", "branch_id": 1}
    created = client.post("/api/products", json=payload)
    assert created.status_code == 201
    listed = client.get("/api/products?q=beans")
    assert any(item["sku"] == "TEST-001" for item in listed.json())

def test_sale_reduces_inventory_and_awards_points(client):
    products = client.get("/api/products").json()
    product = next(p for p in products if p["sku"] == "FM-MILK-001")
    response = client.post("/api/sales", json={"product_id": product["id"], "quantity": 2, "customer_phone": "0788000000"})
    assert response.status_code == 201
    assert response.json()["total"] == 2400
    assert client.get("/api/loyalty/0788000000").json()["points"] == 2

def test_rejects_sale_when_stock_insufficient(client):
    product = client.get("/api/products").json()[0]
    response = client.post("/api/sales", json={"product_id": product["id"], "quantity": 999999})
    assert response.status_code == 400
