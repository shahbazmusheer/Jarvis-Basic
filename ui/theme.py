def blend(color, other, amount):
    """Mix two #RRGGBB colours; amount 0 gives `color`, 1 gives `other`."""
    mixed = (
        round(int(color[i:i + 2], 16) * (1 - amount) + int(other[i:i + 2], 16) * amount)
        for i in (1, 3, 5)
    )
    return "#" + "".join(f"{value:02x}" for value in mixed)
