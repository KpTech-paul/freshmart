from flask import Blueprint, jsonify
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models.customer import Customer
from app.routes.common import error_response, json_object, parse_integer


customers_bp = Blueprint("customers", __name__, url_prefix="/api/customers")


def _customer_values(data, require_name=False):
    values = {}
    for field in ("name", "phone", "email"):
        if field not in data:
            continue
        value = data[field]
        if field == "name" and (
            not isinstance(value, str) or not value.strip()
        ):
            raise ValueError("Customer name is required")
        if value is not None and not isinstance(value, str):
            raise ValueError(f"{field} must be a string")
        values[field] = value.strip() if isinstance(value, str) else value
    if "loyalty_points" in data:
        values["loyalty_points"] = parse_integer(
            data["loyalty_points"], "loyalty_points", minimum=0
        )
    if require_name and not values.get("name"):
        raise ValueError("Customer name is required")
    return values


@customers_bp.route("/", methods=["GET"], strict_slashes=False)
def get_customers():
    customers = Customer.query.order_by(Customer.name, Customer.id).all()
    return jsonify([customer.to_dict() for customer in customers]), 200


@customers_bp.route("/", methods=["POST"], strict_slashes=False)
def create_customer():
    data, error = json_object()
    if error:
        return error
    try:
        values = _customer_values(data, require_name=True)
    except ValueError as exception:
        return error_response(str(exception), 400)
    customer = Customer(**values)
    db.session.add(customer)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return error_response("A customer with this phone number already exists", 409)
    return jsonify({
        "message": "Customer created successfully",
        "customer": customer.to_dict()
    }), 201


@customers_bp.route("/<int:customer_id>", methods=["GET"], strict_slashes=False)
def get_customer(customer_id):
    customer = db.session.get(Customer, customer_id)
    if not customer:
        return error_response("Customer not found", 404)
    return jsonify(customer.to_dict()), 200


@customers_bp.route("/<int:customer_id>", methods=["PUT", "PATCH"], strict_slashes=False)
def update_customer(customer_id):
    customer = db.session.get(Customer, customer_id)
    if not customer:
        return error_response("Customer not found", 404)
    data, error = json_object()
    if error:
        return error
    try:
        values = _customer_values(data)
    except ValueError as exception:
        return error_response(str(exception), 400)
    for field, value in values.items():
        setattr(customer, field, value)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return error_response("A customer with this phone number already exists", 409)
    return jsonify({
        "message": "Customer updated successfully",
        "customer": customer.to_dict()
    }), 200


@customers_bp.route("/<int:customer_id>", methods=["DELETE"], strict_slashes=False)
def delete_customer(customer_id):
    customer = db.session.get(Customer, customer_id)
    if not customer:
        return error_response("Customer not found", 404)
    db.session.delete(customer)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return error_response("Customers with completed sales cannot be deleted", 409)
    return "", 204
