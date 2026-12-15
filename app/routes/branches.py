from flask import Blueprint, jsonify
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models.branch import Branch
from app.routes.common import error_response, json_object


branches_bp = Blueprint("branches", __name__, url_prefix="/api/branches")


def _branch_values(data):
    values = {}
    for field in ("name", "location", "phone"):
        if field not in data:
            continue
        value = data[field]
        if field in ("name", "location") and (
            not isinstance(value, str) or not value.strip()
        ):
            raise ValueError(f"{field} is required")
        if value is not None and not isinstance(value, str):
            raise ValueError(f"{field} must be a string")
        values[field] = value.strip() if isinstance(value, str) else value
    return values


@branches_bp.route("/", methods=["GET"], strict_slashes=False)
def get_branches():
    branches = Branch.query.order_by(Branch.name, Branch.id).all()
    return jsonify([branch.to_dict() for branch in branches]), 200


@branches_bp.route("/", methods=["POST"], strict_slashes=False)
def create_branch():
    data, error = json_object()
    if error:
        return error
    try:
        values = _branch_values(data)
        if not values.get("name") or not values.get("location"):
            raise ValueError("name and location are required")
    except ValueError as exception:
        return error_response(str(exception), 400)
    branch = Branch(**values)
    db.session.add(branch)
    db.session.commit()
    return jsonify({
        "message": "Branch created successfully",
        "branch": branch.to_dict()
    }), 201


@branches_bp.route("/<int:branch_id>", methods=["GET"], strict_slashes=False)
def get_branch(branch_id):
    branch = db.session.get(Branch, branch_id)
    if not branch:
        return error_response("Branch not found", 404)
    return jsonify(branch.to_dict()), 200


@branches_bp.route("/<int:branch_id>", methods=["PUT", "PATCH"], strict_slashes=False)
def update_branch(branch_id):
    branch = db.session.get(Branch, branch_id)
    if not branch:
        return error_response("Branch not found", 404)
    data, error = json_object()
    if error:
        return error
    try:
        values = _branch_values(data)
    except ValueError as exception:
        return error_response(str(exception), 400)
    for field, value in values.items():
        setattr(branch, field, value)
    db.session.commit()
    return jsonify({
        "message": "Branch updated successfully",
        "branch": branch.to_dict()
    }), 200


@branches_bp.route("/<int:branch_id>", methods=["DELETE"], strict_slashes=False)
def delete_branch(branch_id):
    branch = db.session.get(Branch, branch_id)
    if not branch:
        return error_response("Branch not found", 404)
    db.session.delete(branch)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return error_response(
            "Branches with products or sales cannot be deleted", 409
        )
    return "", 204
