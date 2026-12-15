from pydantic import BaseModel, Field

class ProductCreate(BaseModel):
    sku: str = Field(min_length=2, max_length=40)
    name: str = Field(min_length=2, max_length=150)
    category: str = "General"
    price: float = Field(gt=0)
    stock: int = Field(ge=0)
    branch_id: int = 1

class SaleCreate(BaseModel):
    branch_id: int = 1
    product_id: int
    quantity: int = Field(gt=0)
    customer_phone: str | None = None

class SupplierOrderCreate(BaseModel):
    supplier_name: str = Field(min_length=2)
    product_name: str = Field(min_length=2)
    quantity: int = Field(gt=0)
