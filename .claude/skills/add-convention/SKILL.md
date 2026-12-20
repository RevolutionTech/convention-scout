---
name: add-convention
description: Guides Claude and the user through adding a new board game convention to Convention Scout, from an empty folder to a published guide. Use when the user asks to add, create, set up, or start a guide for a new convention, for example "add Gen Con 2027" or "make a guide for <con>". Do not use it to refresh a convention that already exists. Use `refresh-convention` for that.
---

# Add a convention

This skill builds a new convention guide step by step.
Read `AGENTS.md` first.
Then read and follow `docs/steps/rules.md`.
`docs/convention-json.md` lists every field of `convention.json`.

## 1. Interview

Ask the user for:

- The convention name and year.
- The dates and the city.
- The BGG preview URL. This is optional.
- Where the maps are (URL or file).
- Whether the convention has a game library, and where its list comes from. A library is the convention's own collection of games to borrow. The list can come from a command or from a person.
- Showcase lists. This is optional. A showcase is a list of highlighted games, and it can have a BGG geeklist of booths.
- Other badge lists. This is optional. A badge marks games with an attribute, for example a loaner shelf.
- The people in the group.

Then:

1. Choose an id with lowercase letters, digits, and dashes, for example `<name>-<year>`. Confirm it with the user.
2. Run `python3 build/scout.py new <id>`.
3. Open `data/conventions/<id>/convention.json`. Fill `title`, `subtitle`, `dates` (free text, for example "Dec 4–6, 2026"), and `place`.
4. Set the `pdf` footer and file name. See `docs/convention-json.md`.
5. Keep `storageKey` at its default. Tell the user to never change it after the first publish. A new key erases all Seen marks.

## 2. Maps

**User step.** Each map must be in `data/conventions/<id>/maps/`.

1. Tell the user to copy each map PDF or image into that folder.
2. Or ask the user to approve a download. Name the file and the source first. Download it only after the user says yes.
3. Wait until the user says the maps are in place.

Then inspect each map:

1. Render a page to an image: `swift build/render_page.swift <pdf> <page> <scale> <out.png>`. Look at the image.
2. For a PDF, find printed labels: `swift build/find.swift <pdf> <page> <queries-file> <out.json>`. The queries file has one query per line. The output maps each query to `[x, y, height]` as fractions of the page.
3. Choose a placement type for each map:
   - `pdf-labels`: a PDF that has printed booth labels.
   - `grid`: numbered blocks on columns and rows.
   - `points`: positions that you measure by hand on the image.
4. Add the map to `maps` in `convention.json`. Use the fields in `docs/convention-json.md`.

Map ids must be unique. They cannot be `area` or `showcase`.
A `pdf-labels` map needs a PDF source.
`build/scout/config.py` checks these rules.

## 3. BGG preview and notes

Put the preview id and URL in `sources.bggPreview`.
Then read and follow `docs/steps/export-notes.md`.

## 4. Text rules

1. Run `python3 build/scout.py build <id>`. The build fetches the preview.
2. Read the location texts that the build prints for each game.
3. Write `textRules`. A rule turns a text such as "Booth 1234" into a map and a key.
4. Build again. Report each text that still matches no spot.

If the preview has no locations, use exhibitor files. `sources.exhibitors` maps exhibitor names to booths. See `docs/convention-json.md`.

## 5. Library, showcases, and badges (optional)

Skip this step if the convention has none of them.

- Add the `library`, each showcase, and each badge to `convention.json`. See `docs/convention-json.md`.
- Create the list files in `inputs/`. Read and follow `docs/steps/lists.md`.

## 6. Build and fix

Read and follow `docs/steps/build-and-fix.md`.

## 7. Check the page

Read and follow `docs/steps/check-page.md`.

## 8. Publish

Claude publishes. The user shares.

1. Read and follow "First publish" in `docs/steps/publish.md`.
2. Read and follow "Hub" in the same file.

**User step.** Claude cannot change who can see an artifact.

1. Open the artifact on claude.ai.
2. Use its share control to share it or make it public.
3. Tell Claude when this is done.

## Done when

- [ ] `build <id>` runs with no error.
- [ ] Every game is on a map, or the user accepts the games that are not.
- [ ] The page shows the right card count, pins, and thumbnails, and the console has no errors.
- [ ] The guide is published, and `artifactUrl` is set.
- [ ] The hub is rebuilt and republished.
- [ ] The user has shared the artifact.
- [ ] No private data is in a tracked file.
