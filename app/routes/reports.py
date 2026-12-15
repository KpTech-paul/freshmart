from datetime import date, datetime, time, timedelta
from decimal import Decimal

from flask import Blueprint, jsonify, request
from sqlalchemy import func

from app.extensions import db
from app.models.sale import Sale, SaleItem
from app.routes.common import error_response, parse_integer


reports_bp = Blueprint("reports", __name__, url_prefix="/api/reports")


@reports_bp.route("/summary", methods=["GET"], strict_slashes=False)
def get_summary():
    filters = []
    branch_id = request.args.get("branch_id")
    start = request.args.get("start")
    end = request.args.get("end")
    try:
        if branch_id:
            filters.append(Sale.branch_id == parse_integer(
                branch_id, "branch_id", minimum=1
            ))
        if start:
            filters.append(Sale.sale_date >= datetime.combine(
                date.fromisoformat(start), time.min
            ))
        if end:
            filters.append(Sale.sale_date < datetime.combine(
                date.fromisoformat(end) + timedelta(days=1), time.min
            ))
    except ValueError:
        return error_response("Invalid branch or date filter", 400)

    revenue_query = db.session.query(
        func.coalesce(func.sum(Sale.total_amount), 0),
        func.count(Sale.id),
        func.coalesce(func.avg(Sale.total_amount), 0)
    ).filter(*filters)
    total_revenue, total_sales, average_sale = revenue_query.one()

    items_query = db.session.query(
        func.coalesce(func.sum(SaleItem.quantity), 0)
    ).join(Sale, Sale.id == SaleItem.sale_id).filter(*filters)
    items_sold = items_query.scalar()

    period_rows = db.session.query(
        func.date(Sale.sale_date).label("period"),
        func.count(Sale.id).label("sales_count"),
        func.sum(Sale.total_amount).label("revenue")
    ).filter(*filters).group_by(
        func.date(Sale.sale_date)
    ).order_by(
        func.date(Sale.sale_date).desc()
    ).limit(30).all()

    return jsonify({
        "total_revenue": float(total_revenue or Decimal("0")),
        "total_sales": int(total_sales or 0),
        "items_sold": int(items_sold or 0),
        "average_sale": float(average_sale or Decimal("0")),
        "periods": [{
            "period": row.period.isoformat(),
            "sales_count": int(row.sales_count),
            "revenue": float(row.revenue or Decimal("0"))
        } for row in period_rows]
    }), 200
