"""Shared shape of a spot: one place on a map (or off every map) where games can be found."""


def make_spot(spot_id, group, label, detail, map_id, x, y, order):
    return {"id": spot_id, "group": group, "label": label, "detail": detail,
            "map": map_id, "x": x, "y": y, "order": order}
