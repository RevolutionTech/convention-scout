from .spots import make_spot


class GridPlacer:
    """Blocks on a floor plan form a grid: the tens digit is the column, the units digit the row."""

    def __init__(self, map_config):
        self.map_id = map_config["id"]
        self.placement = map_config["placement"]
        self.columns = {int(k): v for k, v in self.placement["columns"].items()}
        self.rows = {int(k): v for k, v in self.placement["rows"].items()}
        self.specials = {int(k): v for k, v in self.placement.get("specials", {}).items()}

    def position(self, block):
        """Return the block's (x, y) as fractions of the map image, or None when the grid has no such block."""
        if block in self.specials:
            px, py = self.specials[block]
        else:
            px, py = self.columns.get(block // 10), self.rows.get(block % 10)
        if px is None or py is None:
            return None
        width, height = self.placement["size"]
        return px / width, py / height

    def build_spot(self, key):
        placement = self.placement
        block = int(key[:2])
        position = self.position(block)
        return make_spot(
            f"{placement['idPrefix']}-{key}", placement["group"], placement["label"].format(key=key),
            placement["detail"].format(block=block),
            self.map_id if position else None, position and position[0], position and position[1],
            [placement["rank"], block])
