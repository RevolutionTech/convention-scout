PREVIEW_URL = "https://api.geekdo.com/api/previewitem?previewid={preview_id}&pageid={page}&pagesize=50"


def fetch_preview_items(fetcher, preview_id, availability_labels):
    items, page = [], 1
    while True:
        batch = fetcher.get_json(PREVIEW_URL.format(preview_id=preview_id, page=page))
        publisher_names = batch.get("publisherMap") or {}
        for raw in batch["data"]:
            items.append({
                "itemid": raw["id"],
                "objectid": raw["item"]["id"],
                "geekitem": raw["geekitem"],
                "location": raw.get("location"),
                "publisher_names": [publisher_names[p] for p in raw.get("publisherids") or [] if p in publisher_names],
                "thumbnail": (raw.get("imageSets") or {}).get("previewthumb"),
                "status": availability_labels.get(raw.get("availabilityStatus"), raw.get("availabilityStatus")),
                "msrp": raw.get("msrp"),
                "showprice": raw.get("showprice"),
            })
        if page >= batch["pagination"]["totalPages"]:
            return items
        page += 1
