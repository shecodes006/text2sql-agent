import pandas as pd


def friendly_reason(reason: str) -> str:
    """Turn a validator message into something a business user can act on."""
    if "did not return valid SQL" in reason:
        return ("I couldn't turn that into a safe database query. "
                "Try asking a question about orders, sales, customers, sellers, products or reviews.")
    return reason.replace("Blocked: ", "", 1)


def pick_chart(df: pd.DataFrame):
    """Return ('metric'|'line'|'bar'|None, data). Simple, predictable rules."""
    if df is None or df.empty:
        return None, None
    if df.shape == (1, 1):
        return "metric", df
    if df.shape[1] < 2 or len(df) > 50 or len(df) < 2:
        return None, None
    label = df.columns[0]
    numeric = [c for c in df.columns[1:] if pd.api.types.is_numeric_dtype(df[c])]
    if not numeric:
        return None, None
    data = df[[label] + numeric].set_index(label)
    is_time = pd.api.types.is_datetime64_any_dtype(df[label]) or any(
        k in str(label).lower() for k in ("month", "date", "year", "day"))
    return ("line" if is_time else "bar"), data