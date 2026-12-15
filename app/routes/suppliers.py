from flask import Blueprint, jsonify
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models.supplier import Supplier
from app.routes.common import error_response, json_object


suppliers_bp = Blueprint("suppliers", __name__, url_prefix="/api/suppliers")


def _supplier_values(data, require_name=False):
    values = {}
    for field in ("name", "contact_person", "phone", "email", "address"):
        if field not in data:
            continue
        value = data[field]
        if field == "name" and (
            not isinstance(value, str) or not value.strip()
        ):
            raise ValueError("Supplier name is required")
        if value is not None and not isinstance(value, str):
            raise ValueError(f"{field} must be a string")
        values[field] = value.strip() if isinstance(value, str) else value
    if require_name and not values.get("name"):
        raise ValueError("Supplier name is required")
    return values


@suppliers_bp.route("/", methods=["GET"], strict_slashes=False)
def get_suppliers():
    suppliers = Supplier.query.order_by(Supplier.name, Supplier.id).all()
    return jsonify([supplier.to_dict() for supplier in suppliers]), 200


@suppliers_bp.route("/", methods=["POST"], strict_slashes=False)
def create_supplier():
    data, error = json_object()
    if error:
        return error
    try:
        values = _supplier_values(data, require_name=True)
    except ValueError as exception:
        return error_response(str(exception), 400)
    supplier = Supplier(**values)
    db.session.add(supplier)
    db.session.commit()
    return jsonify({
        "message": "Supplier created successfully",
        "supplier": supplier.to_dict()
    }), 201


@suppliers_bp.route("/<int:supplier_id>", methods=["GET"], strict_slashes=False)
def get_supplier(supplier_id):
    supplier = db.session.get(Supplier, supplier_id)
    if not supplier:
        return error_response("Supplier not found", 404)
    return jsonify(supplier.to_dict()), 200


@suppliers_bp.route("/<int:supplier_id>", methods=["PUT", "PATCH"], strict_slashes=False)
def update_supplier(supplier_id):
    supplier = db.session.get(Supplier, supplier_id)
    if not supplier:
        return error_response("Supplier not found", 404)
    data, error = json_object()
    if error:
        return error
    try:
        values = _supplier_values(data)
    except ValueError as exception:
        return error_response(str(exception), 400)
    for field, value in values.items():
        setattr(supplier, field, value)
    db.session.commit()
    return jsonify({
        "message": "Supplier updated successfully",
        "supplier": supplier.to_dict()
    }), 200


@suppliers_bp.route("/<int:supplier_id>", methods=["DELETE"], strict_slashes=False)
def delete_supplier(supplier_id):
    supplier = db.session.get(Supplier, supplier_id)
    if not supplier:
        return error_response("Supplier not found", 404)
    if supplier.purchase_orders:
        return error_response("Suppliers with purchase orders cannot be deleted", 409)
    db.session.delete(supplier)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return error_response("Supplier could not be deleted", 409)
    return "", 204
