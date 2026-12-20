# Build and fix

1. Run `python3 build/scout.py build <id>`.
2. Read "Not on any map". It lists the games that have no spot.
3. Read "Changes since the last build". It lists the games that were added, removed, or moved. The first build prints nothing here.
4. Fix each wrong or missing location. Add an entry to `sources.overrides` (preview item id to location text), or add a text rule.
5. Build again. Repeat until the user is happy.

## Cache

The build caches BGG game data in `cache/<id>/bgg/` and thumbnails in `cache/<id>/thumbs/`.
Delete a cached file to fetch it again.

## BGG endpoint names

BGG renamed endpoints before.
`geekpreviewitems` became `previewitem`.
`listitems` became `listitem`.
If a build fails with a 404, open the page in a browser.
Look for the new endpoint name in the network requests.
Then change the URL in `build/scout/sources/`.
