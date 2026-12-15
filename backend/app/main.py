from fastapi import FastAPI, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func
import os
from .database import Base, engine, get_db
from . import models, schemas
from .services import calculate_sale_total, points_earned

app = FastAPI(title="FreshMart REST API", version="1.0.0")

@app.on_event("startup")
def startup():
    # Tests provide an isolated database through dependency overrides.
    if os.getenv("FRESHMART_SKIP_STARTUP") == "1":
        return
    Base.metadata.create_all(bind=engine)
    db = next(get_db())
    try:
        if db.query(models.Branch).count() == 0:
            db.add_all([
                models.Branch(name="FreshMart Kimironko", location="Kimironko, Kigali"),
                models.Branch(name="FreshMart Remera", location="Remera, Kigali"),
                models.Branch(name="FreshMart Nyabugogo", location="Nyabugogo, Kigali"),
            ])
            db.commit()
        if db.query(models.Product).count() == 0:
            db.add_all([
                models.Product(sku="FM-RICE-001", name="Rice 5kg", category="Groceries", price=8500, stock=45, branch_id=1),
                models.Product(sku="FM-MILK-001", name="Fresh milk 1L", category="Dairy", price=1200, stock=80, branch_id=1),
                models.Product(sku="FM-OIL-001", name="Cooking oil 1L", category="Groceries", price=3500, stock=32, branch_id=2),
                models.Product(sku="FM-BREAD-001", name="White bread", category="Bakery", price=900, stock=55, branch_id=3),
            ])
            db.commit()
    finally:
        db.close()

@app.get("/health")
def health():
    return {"status": "healthy", "service": "freshmart-api"}

@app.get("/api/branches")
def branches(db: Session = Depends(get_db)):
    return [{"id": b.id, "name": b.name, "location": b.location} for b in db.query(models.Branch).order_by(models.Branch.id).all()]

@app.get("/api/products")
def products(q: str | None = None, branch_id: int | None = None, db: Session = Depends(get_db)):
    query = db.query(models.Product)
    if q:
        query = query.filter(models.Product.name.ilike(f"%{q}%"))
    if branch_id:
        query = query.filter(models.Product.branch_id == branch_id)
    return [{"id": p.id, "sku": p.sku, "name": p.name, "category": p.category, "price": p.price, "stock": p.stock, "branch_id": p.branch_id} for p in query.order_by(models.Product.name).all()]

@app.post("/api/products", status_code=201)
def create_product(payload: schemas.ProductCreate, db: Session = Depends(get_db)):
    if db.query(models.Product).filter_by(sku=payload.sku).first():
        raise HTTPException(409, "SKU already exists")
    item = models.Product(**payload.model_dump())
    db.add(item); db.commit(); db.refresh(item)
    return {"id": item.id, "sku": item.sku, "name": item.name, "price": item.price, "stock": item.stock}

@app.get("/api/inventory")
def inventory(db: Session = Depends(get_db)):
    return [{"id": p.id, "sku": p.sku, "name": p.name, "stock": p.stock, "branch_id": p.branch_id} for p in db.query(models.Product).order_by(models.Product.branch_id).all()]

@app.post("/api/sales", status_code=201)
def create_sale(payload: schemas.SaleCreate, db: Session = Depends(get_db)):
    product = db.query(models.Product).filter_by(id=payload.product_id).with_for_update().first()
    if not product:
        raise HTTPException(404, "Product not found")
    if product.stock < payload.quantity:
        raise HTTPException(400, "Insufficient stock")
    total = calculate_sale_total(product.price, payload.quantity)
    product.stock -= payload.quantity
    sale = models.Sale(branch_id=payload.branch_id, product_id=product.id, quantity=payload.quantity, total=total, customer_phone=payload.customer_phone)
    db.add(sale)
    if payload.customer_phone:
        account = db.query(models.LoyaltyAccount).filter_by(phone=payload.customer_phone).first()
        if not account:
            account = models.LoyaltyAccount(phone=payload.customer_phone, customer_name="FreshMart customer", points=0)
            db.add(account)
        account.points += points_earned(total)
    db.commit(); db.refresh(sale)
    return {"sale_id": sale.id, "total": sale.total, "quantity": sale.quantity, "remaining_stock": product.stock}

@app.get("/api/sales/daily")
def daily_sales(branch_id: int | None = None, db: Session = Depends(get_db)):
    query = db.query(func.count(models.Sale.id), func.coalesce(func.sum(models.Sale.total), 0))
    if branch_id:
        query = query.filter(models.Sale.branch_id == branch_id)
    count, revenue = query.one()
    return {"sales_count": count, "revenue_rwf": float(revenue)}

@app.post("/api/suppliers/orders", status_code=201)
def supplier_order(payload: schemas.SupplierOrderCreate, db: Session = Depends(get_db)):
    order = models.SupplierOrder(**payload.model_dump())
    db.add(order); db.commit(); db.refresh(order)
    return {"id": order.id, "supplier_name": order.supplier_name, "product_name": order.product_name, "quantity": order.quantity, "status": order.status}

@app.get("/api/loyalty/{phone}")
def loyalty(phone: str, db: Session = Depends(get_db)):
    account = db.query(models.LoyaltyAccount).filter_by(phone=phone).first()
    if not account:
        return {"phone": phone, "customer_name": None, "points": 0}
    return {"phone": account.phone, "customer_name": account.customer_name, "points": account.points}
