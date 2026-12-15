from collections import defaultdict
from datetime import datetime
from decimal import Decimal

from flask import Blueprint, jsonify, request

from app.extensions import db
from app.models.branch import Branch
from app.models.product import Product
from app.models.purchase_order import PurchaseOrder, PurchaseOrderItem
from app.models.supplier import Supplier
from app.routes.common import error_response, json_object, parse_decimal, parse_integer


purchase_orders_bp = Blueprint(
    "purchase_orders", __name__, url_prefix="/api/purchase-orders"
)


@purchase_orders_bp.route("/", methods=["GET"], strict_slashes=False)
def get_purchase_orders():
    query = PurchaseOrder.query
    status = request.args.get("status")
    supplier_id = request.args.get("supplier_id")
    branch_id = request.args.get("branch_id")
    try:
        if status:
            if status not in {"ordered", "received", "cancelled"}:
                raise ValueError("Invalid purchase order status")
            query = query.filter_by(status=status)
        if supplier_id:
            query = query.filter_by(
                supplier_id=parse_integer(supplier_id, "supplier_id", minimum=1)
            )
        if branch_id:
            query = query.filter_by(
                branch_id=parse_integer(branch_id, "branch_id", minimum=1)
            )
    except ValueError as error:
        return error_response(str(error), 400)
    orders = query.order_by(
        PurchaseOrder.order_date.desc(), PurchaseOrder.id.desc()
    ).all()
    return jsonify([order.to_dict() for order in orders]), 200


@purchase_orders_bp.route("/", methods=["POST"], strict_slashes=False)
def create_purchase_order():
    data, error = json_object()
    if error:
        return error
    raw_items = data.get("items")
    if not isinstance(raw_items, list) or not raw_items:
        return error_response("At least one purchase order item is required", 400)
    try:
        supplier_id = parse_integer(data.get("supplier_id"), "supplier_id", minimum=1)
        branch_id = parse_integer(data.get("branch_id"), "branch_id", minimum=1)
        quantities = defaultdict(int)
        costs = {}
        for item in raw_items:
            if not isinstance(item, dict):
                raise ValueError("Each item must be a JSON object")
            product_id = parse_integer(item.get("product_id"), "product_id", minimum=1)
            quantity = parse_integer(item.get("quantity"), "quantity", minimum=1)
            unit_cost = parse_decimal(item.get("unit_cost"), "unit_cost", minimum=0)
            if product_id in costs and costs[product_id] != unit_cost:
                raise ValueError("Repeated products must use the same unit_cost")
            quantities[product_id] += quantity
            costs[product_id] = unit_cost
    except ValueError as exception:
        return error_response(str(exception), 400)

    supplier = db.session.get(Supplier, supplier_id)
    branch = db.session.get(Branch, branch_id)
    if not supplier:
        return error_response("Supplier not found", 404)
    if not branch:
        return error_response("Branch not found", 404)
    products = Product.query.filter(Product.id.in_(sorted(quantities))).all()
    product_map = {product.id: product for product in products}
    missing = sorted(set(quantities) - set(product_map))
    if missing:
        return error_response(f"Product not found: {missing[0]}", 404)
    if any(product.branch_id != branch_id for product in products):
        return error_response(
            "All purchase order products must belong to the selected branch", 400
        )

    order = PurchaseOrder(
        supplier_id=supplier_id,
        branch_id=branch_id,
        status="ordered"
    )
    for product_id, quantity in quantities.items():
        order.items.append(PurchaseOrderItem(
            product_id=product_id,
            quantity=quantity,
            unit_cost=costs[product_id]
        ))
    db.session.add(order)
    db.session.commit()
    return jsonify({
        "message": "Purchase order created successfully",
        "purchase_order": order.to_dict()
    }), 201


@purchase_orders_bp.route(
    "/<int:order_id>", methods=["GET"], strict_slashes=False
)
def get_purchase_order(order_id):
    order = db.session.get(PurchaseOrder, order_id)
    if not order:
        return error_response("Purchase order not found", 404)
    return jsonify(order.to_dict()), 200


@purchase_orders_bp.route(
    "/<int:order_id>", methods=["PATCH"], strict_slashes=False
)
def update_purchase_order(order_id):
    order = db.session.get(PurchaseOrder, order_id)
    if not order:
        return error_response("Purchase order not found", 404)
    data, error = json_object()
    if error:
        return error
    status = data.get("status")
    if status != "cancelled":
        return error_response("Only ordered purchase orders can be cancelled", 400)
    if order.status != "ordered":
        return error_response("Only ordered purchase orders can be cancelled", 409)
    order.status = "cancelled"
    db.session.commit()
    return jsonify({
        "message": "Purchase order cancelled successfully",
        "purchase_order": order.to_dict()
    }), 200


@purchase_orders_bp.route(
    "/<int:order_id>/receive", methods=["POST"], strict_slashes=False
)
def receive_purchase_order(order_id):
    order = db.session.query(PurchaseOrder).filter_by(
        id=order_id
    ).with_for_update().first()
    if not order:
        return error_response("Purchase order not found", 404)
    if order.status != "ordered":
        return error_response("Only ordered purchase orders can be received", 409)
    product_ids = sorted({item.product_id for item in order.items})
    products = Product.query.filter(
        Product.id.in_(product_ids)
    ).order_by(Product.id).with_for_update().all()
    product_map = {product.id: product for product in products}
    for item in order.items:
        product = product_map.get(item.product_id)
        if not product:
            return error_response(
                f"Product {item.product_id} no longer exists", 409
            )
        if product.branch_id != order.branch_id:
            return error_response(
                f"Product {product.name} no longer belongs to the order branch", 409
            )
        product.quantity += item.quantity
    order.status = "received"
    order.received_at = datetime.utcnow()
    db.session.commit()
    return jsonify({
        "message": "Purchase order received and inventory updated",
        "purchase_order": order.to_dict()
    }), 200
