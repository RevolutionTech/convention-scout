from .spots import make_spot


class PointsPlacer:
    """Places spots at hand-measured pixel positions. Keys with no point fall back to a point for their first character."""

    def __init__(self, map_config):
        self.map_id = map_config["id"]
        self.placement = map_config["placement"]

    def build_spot(self, key):
        placement = self.placement
        named = placement.get("named", {}).get(key)
        if named:
            return self._spot(named["id"], named["label"], named["detail"], named["point"], [placement["rank"], named["order"]])
        point = placement["points"].get(key) or placement["prefixPoints"][key[0]]
        order_digits = placement.get("orderDigits", len(key))
        return self._spot(f"{placement['idPrefix']}-{key}", placement["label"].format(key=key),
                          placement["detailByPrefix"][key[0]], point, [placement["rank"], int(key[:order_digits])])

    def _spot(self, spot_id, label, detail, point, order):
        width, height = self.placement["size"]
        return make_spot(spot_id, self.placement["group"], label, detail, self.map_id, point[0] / width, point[1] / height, order)
