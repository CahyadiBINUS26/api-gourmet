def format_short_price(value):
    if value >= 1_000_000_000:
        return f"{value / 1_000_000_000:.1f} M"  # Miliar
    elif value >= 1_000_000:
        return f"{value / 1_000_000:.1f} jt"     # Juta
    elif value >= 1_000:
        return f"{value / 1_000:.0f}K"           # Ribu
    return str(value)
