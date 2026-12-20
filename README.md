# PAXU 2026 Game Scout

Published artifact: https://claude.ai/artifact/CFamzjCQyEn7ixx2x7qVYZ

## Refresh

1. Export interest levels and notes. In Chrome, signed in to BGG, open the
   [preview](https://boardgamegeek.com/geekpreview/94/pax-unplugged-2026-preview) and run
   `fetch('/api/previewnote?previewid=94').then(r => r.json())`.
   Save `{"items": [{itemid, priority, notes}, ...]}` to `input/bgg-notes.json`.
   The same-origin path is required: `api.geekdo.com` rejects it without the site's auth header.
   Priority 1 = Must Have, 2 = Interested, 3 = Undecided, 4 = not reviewed yet.
2. Run `python3 -I build/build.py` from this folder. The script prints each game's location and the games it could not place.
3. First Look games live in `input/first-look.json` (`{"games": [{"name", "bggId", "people": [...]}]}`). A refresh does not change this file; edit it by hand.
   A game in the preview gets First Look as an extra location and the listed people added. A game not in the preview is added with its BGG data and First Look as its only location.
   The build also reads the [First Look showcase geeklist](https://boardgamegeek.com/geeklist/386835/pax-unplugged-2026-first-look-showcase) and adds any "Booth …" its entry names.
4. Game Library: `input/pax-library.json` holds the BGG ids in the PAX Unplugged game library. Save it again from the Supabase project "Board Games" when the library changes:
   `select g.bgg_id from where_to_play.collection_games cg join where_to_play.games g on g.id = cg.game_id where cg.collection_id = 12`.
   Games are matched by BGG id only, so a different edition with the same name does not count.
5. Fix a wrong or missing location in `input/overrides.json` (`{"<preview itemid>": "Booth 1234"}`), then run the build again.
6. Publish `site/index.html` with `root: site` and every file under `site/` to the same artifact URL.

Game data comes from `api.geekdo.com/api/previewitem?previewid=94&pageid=N&pagesize=50` (no login). BGG renamed this endpoint once (it was `geekpreviewitems`), and the geeklist endpoint too (`listitems` became `listitem`). If the build fails with a 404, open the preview in a browser and look for the new name in the network requests.

Thumbnails and BGG descriptions are cached. Delete `site/thumbs/<id>.jpg` or `cache/bgg/thing_<id>.json` to fetch one again.
