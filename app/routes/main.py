
from flask import Blueprint, jsonify

main_bp = Blueprint("main", __name__)

@main_bp.route("/")
def home():
    return jsonify({
        "application": "FreshMart",
        "description": "Supermarket Management System",
        "status": "running",
        "modules": [
            "Point of Sale",
            "Inventory Management",
            "Supplier Ordering",
            "Customer Loyalty",
            "Sales Reporting"
        ]
    })

@main_bp.route("/health")
def health():
    return jsonify({
        "status": "healthy"
    }), 200