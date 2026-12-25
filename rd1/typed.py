"""Compare admitted JSON values without Python's bool/number coercion."""
from decimal import Decimal


def is_number(value):
    return type(value) in (int, float, Decimal)


def equal(left, right):
    if is_number(left) and is_number(right):
        return Decimal(str(left)) == Decimal(str(right))
    if type(left) is not type(right):
        return False
    if isinstance(left, list):
        return len(left) == len(right) and all(equal(a, b) for a, b in zip(left, right))
    if isinstance(left, dict):
        return left.keys() == right.keys() and all(equal(v, right[k]) for k, v in left.items())
    return left == right
