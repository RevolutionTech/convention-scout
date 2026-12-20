import re

GEEKLIST_URL = "https://api.geekdo.com/api/listitem?listid={list_id}&page={page}"


def fetch_booth_texts(fetcher, geeklist):
    """Map BGG ids to booth texts that the entries of a geeklist name."""
    booths, page = {}, 1
    while True:
        batch = fetcher.get_json(GEEKLIST_URL.format(list_id=geeklist["id"], page=page))
        for list_item in batch["data"]:
            texts = [geeklist["boothText"].format(m.group(1))
                     for m in re.finditer(geeklist["boothPattern"], list_item.get("body") or "", re.I)]
            if texts:
                booths.setdefault(str(list_item["item"]["id"]), []).extend(texts)
        if page * batch["pagination"]["perPage"] >= batch["pagination"]["total"]:
            return booths
        page += 1
