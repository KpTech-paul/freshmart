from decimal import Decimal, InvalidOperation

from flask import jsonify, request


def json_object():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return None, (jsonify({"error": "A JSON object is required"}), 400)
    return data, None


def parse_integer(value, field, minimum=None):
    if isinstance(value, bool):
        raise ValueError(f"{field} must be an integer")
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        raise ValueError(f"{field} must be an integer") from None
    if str(value).strip() not in (str(parsed), f"+{parsed}"):
        raise ValueError(f"{field} must be an integer")
    if minimum is not None and parsed < minimum:
        raise ValueError(f"{field} must be at least {minimum}")
    return parsed


def parse_decimal(value, field, minimum=None):
    try:
        parsed = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        raise ValueError(f"{field} must be a valid number") from None
    if not parsed.is_finite():
        raise ValueError(f"{field} must be a finite number")
    if minimum is not None and parsed < minimum:
        raise ValueError(f"{field} must be at least {minimum}")
    return parsed


def error_response(message, status):
    return jsonify({"error": message}), status
