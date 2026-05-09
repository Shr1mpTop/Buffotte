from datetime import date, datetime


def serialize_temporal_fields(row: dict) -> dict:
    """Convert date/datetime values in a row to JSON-friendly strings in place."""
    for key, value in row.items():
        if isinstance(value, (datetime, date)):
            row[key] = value.isoformat()
    return row


def serialize_numeric_fields(row: dict) -> dict:
    """Convert Decimal-like values to floats while leaving plain primitives alone."""
    for key, value in row.items():
        if hasattr(value, "__float__") and not isinstance(value, (int, float, type(None), bool)):
            row[key] = float(value)
    return row
