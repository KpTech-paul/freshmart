def calculate_sale_total(price: float, quantity: int) -> float:
    if price <= 0:
        raise ValueError("Price must be positive")
    if quantity <= 0:
        raise ValueError("Quantity must be positive")
    return round(price * quantity, 2)

def points_earned(total: float) -> int:
    if total < 0:
        raise ValueError("Sale total cannot be negative")
    return int(total // 1000)
