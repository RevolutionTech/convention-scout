---
name: add-convention
description: Guides Claude and the user through adding a new board game convention to Convention Scout, from an empty folder to a published guide. Use when the user asks to add, create, set up, or start a guide for a new convention, for example "add Gen Con 2027" or "make a guide for <con>". Do not use it to refresh a convention that already exists.
---

# Add a convention

This skill builds a new convention guide step by step.
Read `AGENTS.md` first.
`reference.md` in this folder lists every field of `convention.json`.

Rules for this skill:

- A **User step** needs the user to act. Explain each action in short numbered sub-steps. Then stop. Wait until the user says the step is done.
- Never write real names, notes, or private data into a tracked file. The folders `data/`, `cache/`, and `dist/` are ignored by git. Keep that data there.
- Ask before you download a file. Name the file, the source, and the size.
- Ask the user before each step that publishes or shares something.

## 1. Interview

Ask the user for:

- The convention name and year.
- The dates and the city.
- The BGG preview URL. This is optional.
- Where the maps are (URL or file).
- Showcase lists. This is optional. A showcase is a list of highlighted games, and it can have a BGG geeklist of booths.
- Badge lists. This is optional. A badge marks games with an attribute, for example a game library.
- The people in the group.

Then:

1. Choose an id with lowercase letters, digits, and dashes, for example `<name>-<year>`. Confirm it with the user.
2. Run `python3 build/scout.py new <id>`.
3. Open `data/conventions/<id>/convention.json`. Fill `title`, `subtitle`, `dates` (free text, for example "Dec 4–6, 2026"), and `place`.
4. Set the `pdf` footer and file name. See `reference.md`.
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
4. Add the map to `maps` in `convention.json`. Use the fields in `reference.md`.

Map ids must be unique. They cannot be `area` or `showcase`.
A `pdf-labels` map needs a PDF source.
`build/scout/config.py` checks these rules.

## 3. BGG preview and notes

Put the preview id and URL in `sources.bggPreview`.
The build keeps only the preview games that have a note with priority 1 to 3.
So the build shows no games until the notes file exists.

**User step.** BGG shows your notes only to a signed-in browser. The build cannot read them.

First, the user marks the games on the BGG preview page. Tell the user:

- Give each game you want a priority from 1 to 3. Priority 4 means "not reviewed". The build skips it.
- Write the people for each game in its BGG note. Separate people with `/`.
- Tell Claude when the marks are done.

Then export the notes.
Use the same-origin path in the commands below. The host `api.geekdo.com` rejects the request without the site's sign-in header.

The notes file is `data/conventions/<id>/inputs/bgg-notes.json`.
Its form is `{"items": [{"itemid": "...", "priority": 1, "notes": "..."}]}`.

If the Claude in Chrome tools (`mcp__claude-in-chrome__*`) are available, ask the user first. If the user agrees:

1. Ask the user to open the preview page on boardgamegeek.com in Chrome, signed in.
2. In a tab on that site, run: `fetch('/api/previewnote?previewid=<preview id>').then(r => r.json())`.
3. Save the result to `inputs/bgg-notes.json`.

Otherwise, guide the user:

1. Open the preview page on boardgamegeek.com in your own browser. Sign in.
2. Open the developer console. In Chrome on macOS, press Cmd+Option+J.
3. Paste this command and press Return: `fetch('/api/previewnote?previewid=<preview id>').then(r => r.json())`.
4. Copy the result.
5. Save it as `inputs/bgg-notes.json`. Or paste it into the chat, and Claude saves it.

## 4. Text rules

1. Run `python3 build/scout.py build <id>`. The build fetches the preview.
2. Read the location texts that the build prints for each game.
3. Write `textRules`. A rule turns a text such as "Booth 1234" into a map and a key.
4. Build again. Report each text that still matches no spot.

If the preview has no locations, use exhibitor files. `sources.exhibitors` maps exhibitor names to booths. See `reference.md`.

## 5. Showcases and badges (optional)

Skip this step if the convention has neither.

- A showcase list is `{"games": [{"name": "...", "bggId": "...", "people": ["..."]}]}`. The showcase also needs a `spot`, an `idPrefix`, and optionally a `geeklist`.
- A badge list is `{"savedAt": "<date>", "bggIds": [1, 2, 3]}`. The badge needs a filter label and an `icon` (`book` or `star`). It can have a `spot`.
- A badge list can come from a database query. See "Badge lists" in `README.md` for an example.

Write the list files in `inputs/`. Add the entries to `convention.json`. See `reference.md`.

## 6. Build and fix

1. Run `python3 build/scout.py build <id>`.
2. Read the list of games that are not on any map.
3. Fix each one. Add an entry to `sources.overrides` (preview item id to location text), or add a text rule.
4. Build again. Repeat until the user is happy.

## 7. Check the page

1. Start a local server in the background: `python3 -m http.server` from `dist/<id>/`.
2. Open the page in a browser.
3. Check the card count, the map pins, the thumbnails, and the console for errors.
4. Stop the server when you finish.

## 8. Publish

Claude publishes. The user shares.

1. Ask the user to confirm that you may publish.
2. Publish `dist/<id>/` as a **new** private artifact with the claude-artifacts `publish_files` tool. Send `index.html`, `data.json`, `maps/`, and `thumbs/`. The root is `dist/<id>/`.
3. The page makes PDF checklists, so the artifact needs the `downloads` capability. Read `describe_capabilities`. Then call `declare_capabilities`.
4. Put the artifact URL in `artifactUrl` in `convention.json`.
5. Run `python3 build/scout.py hub`.
6. Republish `dist/hub/` to the existing hub artifact. Find it with `list_artifacts`. If none exists, create one.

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
