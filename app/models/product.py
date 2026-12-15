
from app.extensions import db

class Product(db.Model):
    __tablename__ = "products"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    barcode = db.Column(
        db.String(50),
        unique=True,
        nullable=False
    )
    category = db.Column(db.String(100))
    price = db.Column(db.Numeric(10, 2), nullable=False)
    quantity = db.Column(db.Integer, default=0)
    branch_id = db.Column(
        db.Integer,
        db.ForeignKey("branches.id"),
        nullable=False
    )

    branch = db.relationship(
        "Branch",
        backref="products"
    )
    purchase_order_items = db.relationship(
        "PurchaseOrderItem",
        back_populates="product"
    )

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "barcode": self.barcode,
            "category": self.category,
            "price": float(self.price),
            "quantity": self.quantity,
            "branch_id": self.branch_id
        }