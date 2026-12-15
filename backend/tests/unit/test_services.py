import pytest
from app.services import calculate_sale_total, points_earned

def test_calculate_sale_total():
    assert calculate_sale_total(1200, 3) == 3600

def test_points_earned():
    assert points_earned(2500) == 2

@pytest.mark.parametrize("price,quantity", [(0, 1), (100, 0), (-2, 1)])
def test_invalid_sale_values(price, quantity):
    with pytest.raises(ValueError):
        calculate_sale_total(price, quantity)
