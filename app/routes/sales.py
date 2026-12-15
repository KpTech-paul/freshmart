from collections import defaultdict
from datetime import datetime, time, timedelta
from decimal import Decimal

from flask import Blueprint, jsonify, request
from sqlalchemy import func

from app.extensions import db
from app.models.branch import Branch
from app.models.customer import Customer
from app.models.product import Product
from app.models.sale import Sale, SaleItem
from app.routes.common import error_response, json_object, parse_integer


sales_bp = Blueprint("sales", __name__, url_prefix="/api/sales")


def _sale_query():
    query = Sale.query
    branch_id = request.args.get("branch_id")
    customer_id = request.args.get("customer_id")
    start = request.args.get("start")
    end = request.args.get("end")
    try:
        if branch_id:
            query = query.filter_by(
                branch_id=parse_integer(branch_id, "branch_id", minimum=1)
            )
        if customer_id:
            query = query.filter_by(
                customer_id=parse_integer(customer_id, "customer_id", minimum=1)
            )
        if start:
            query = query.filter(Sale.sale_date >= datetime.fromisoformat(start))
        if end:
            query = query.filter(Sale.sale_date < datetime.fromisoformat(end))
    except (ValueError, TypeError):
        raise ValueError("Invalid branch, customer or date filter") from None
    return query


@sales_bp.route("/", methods=["GET"], strict_slashes=False)
def get_sales():
    try:
        sales = _sale_query().order_by(Sale.sale_date.desc(), Sale.id.desc()).all()
    except ValueError as error:
        return error_response(str(error), 400)
    return jsonify([sale.to_dict() for sale in sales]), 200


@sales_bp.route("/", methods=["POST"], strict_slashes=False)
def create_sale():
    data, error = json_object()
    if error:
        return error

    raw_items = data.get("items")
    if not isinstance(raw_items, list) or not raw_items:
        return error_response("At least one sale item is required", 400)
    try:
        requested = defaultdict(int)
        for item in raw_items:
            if not isinstance(item, dict):
                raise ValueError("Each item must be a JSON object")
            product_id = parse_integer(item.get("product_id"), "product_id", minimum=1)
            quantity = parse_integer(item.get("quantity"), "quantity", minimum=1)
            requested[product_id] += quantity
        customer_id = data.get("customer_id")
        if customer_id in ("", None):
            customer_id = None
        else:
            customer_id = parse_integer(customer_id, "customer_id", minimum=1)
        branch_id = data.get("branch_id")
        if branch_id not in ("", None):
            branch_id = parse_integer(branch_id, "branch_id", minimum=1)
        else:
            branch_id = None
    except ValueError as exception:
        return error_response(str(exception), 400)

    if customer_id is not None and not db.session.get(Customer, customer_id):
        return error_response("Customer not found", 404)

    locked_products = (
        Product.query.filter(Product.id.in_(sorted(requested)))
        .order_by(Product.id)
        .with_for_update()
        .all()
    )
    product_map = {product.id: product for product in locked_products}
    missing = sorted(set(requested) - set(product_map))
    if missing:
        return error_response(f"Product not found: {missing[0]}", 404)
    if branch_id is None:
        branches = {product.branch_id for product in locked_products}
        if len(branches) != 1:
            return error_response(
                "Items must be from one branch or branch_id must be provided",
                400
            )
        branch_id = branches.pop()
    if not db.session.get(Branch, branch_id):
        return error_response("Branch not found", 404)
    for product_id, quantity in requested.items():
        product = product_map[product_id]
        if product.branch_id != branch_id:
            return error_response(
                f"Product {product.name} does not belong to the selected branch",
                400
            )
        if product.quantity < quantity:
            return error_response(
                f"Insufficient stock for {product.name}", 409
            )

    total = sum(
        (Decimal(str(product_map[product_id].price)) * quantity
         for product_id, quantity in requested.items()),
        Decimal("0")
    )
    sale = Sale(
        branch_id=branch_id,
        customer_id=customer_id,
        total_amount=total
    )
    for product_id, quantity in requested.items():
        product = product_map[product_id]
        sale.items.append(SaleItem(
            product_id=product_id,
            quantity=quantity,
            unit_price=product.price
        ))
        product.quantity -= quantity
    db.session.add(sale)
    db.session.commit()
    return jsonify({
        "message": "Sale completed successfully",
        "sale": sale.to_dict()
    }), 201


@sales_bp.route("/<int:sale_id>", methods=["GET"], strict_slashes=False)
def get_sale(sale_id):
    sale = db.session.get(Sale, sale_id)
    if not sale:
        return error_response("Sale not found", 404)
    result = sale.to_dict()
    result["items"] = [{
        "product_id": item.product_id,
        "product_name": item.product.name,
        "quantity": item.quantity,
        "unit_price": float(item.unit_price),
        "line_total": float(item.unit_price * item.quantity)
    } for item in sale.items]
    return jsonify(result), 200
