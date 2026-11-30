from sqlalchemy import String, func


def normalize_phone(value: str | None) -> str | None:
    if not value:
        return None
    digits = "".join(char for char in value if char.isdigit())
    return digits or None


def normalize_phone_expr(column):
    return func.replace(func.replace(func.replace(func.coalesce(column, ""), " ", ""), "-", ""), "+", "")


def patient_phone_expr(column):
    """Canonical Bangladesh contact number; historical values stay untouched."""
    from sqlalchemy import case
    digits = func.regexp_replace(func.coalesce(column, ""), "[^0-9]", "", "g")
    return case(
        (digits.like("00880%"), func.substr(digits, 5)),
        (digits.like("880%"), func.substr(digits, 3)),
        else_=digits,
    )
