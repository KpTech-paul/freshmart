from flask import Blueprint, jsonify, request
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models.branch import Branch
from app.models.product import Product
from app.routes.common import error_response, json_object, parse_decimal, parse_integer


products_bp = Blueprint("products", __name__, url_prefix="/api/products")


@products_bp.route("/", methods=["GET"], strict_slashes=False)
def get_products():
    query = Product.query
    branch_id = request.args.get("branch_id")
    category = request.args.get("category")
    search = request.args.get("search", "").strip()
    try:
        if branch_id:
            query = query.filter_by(
                branch_id=parse_integer(branch_id, "branch_id", minimum=1)
            )
        if category:
            query = query.filter(Product.category == category)
        if search:
            query = query.filter(
                db.or_(
                    Product.name.ilike(f"%{search}%"),
                    Product.barcode.ilike(f"%{search}%")
                )
            )
    except ValueError as error:
        return error_response(str(error), 400)
    products = query.order_by(Product.name, Product.id).all()
    return jsonify([product.to_dict() for product in products]), 200


def _product_values(data, existing=None):
    existing = existing or {}
    values = {}
    for field in ("name", "barcode", "category"):
        if field in data:
            value = data[field]
            if field in ("name", "barcode") and (
                not isinstance(value, str) or not value.strip()
            ):
                raise ValueError(f"{field} is required")
            if value is not None and not isinstance(value, str):
                raise ValueError(f"{field} must be a string")
            values[field] = value.strip() if isinstance(value, str) else value
    if "price" in data:
        values["price"] = parse_decimal(data["price"], "price", minimum=0)
    if "quantity" in data:
        values["quantity"] = parse_integer(data["quantity"], "quantity", minimum=0)
    if "branch_id" in data:
        values["branch_id"] = parse_integer(data["branch_id"], "branch_id", minimum=1)

    required = ("name", "barcode", "price", "branch_id")
    for field in required:
        if field not in values and field not in existing:
            raise ValueError(f"{field} is required")
    return values


@products_bp.route("/", methods=["POST"], strict_slashes=False)
def create_product():
    data, error = json_object()
    if error:
        return error
    try:
        values = _product_values(data)
    except ValueError as exception:
        return error_response(str(exception), 400)

    if not db.session.get(Branch, values["branch_id"]):
        return error_response("Branch not found", 404)

    product = Product(**values)
    db.session.add(product)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return error_response("A product with this barcode already exists", 409)
    return jsonify({
        "message": "Product created successfully",
        "product": product.to_dict()
    }), 201


@products_bp.route("/<int:product_id>", methods=["GET"], strict_slashes=False)
def get_product(product_id):
    product = db.session.get(Product, product_id)
    if not product:
        return error_response("Product not found", 404)
    return jsonify(product.to_dict()), 200


@products_bp.route("/<int:product_id>", methods=["PUT", "PATCH"], strict_slashes=False)
def update_product(product_id):
    product = db.session.get(Product, product_id)
    if not product:
        return error_response("Product not found", 404)
    data, error = json_object()
    if error:
        return error
    existing = {
        "name": product.name,
        "barcode": product.barcode,
        "price": product.price,
        "branch_id": product.branch_id
    }
    try:
        values = _product_values(data, existing)
    except ValueError as exception:
        return error_response(str(exception), 400)
    if "branch_id" in values and not db.session.get(Branch, values["branch_id"]):
        return error_response("Branch not found", 404)
    for field, value in values.items():
        setattr(product, field, value)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return error_response("A product with this barcode already exists", 409)
    return jsonify({
        "message": "Product updated successfully",
        "product": product.to_dict()
    }), 200


@products_bp.route("/<int:product_id>", methods=["DELETE"], strict_slashes=False)
def delete_product(product_id):
    product = db.session.get(Product, product_id)
    if not product:
        return error_response("Product not found", 404)
    if product.sale_items:
        return error_response("Products in completed sales cannot be deleted", 409)
    if product.purchase_order_items:
        return error_response("Products in purchase orders cannot be deleted", 409)
    db.session.delete(product)
    db.session.commit()
    return "", 204
