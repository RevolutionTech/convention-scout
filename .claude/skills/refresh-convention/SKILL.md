---
name: refresh-convention
description: Guides Claude and the user through refreshing a convention guide that already exists: new notes, updated lists, rebuild, and republish to the same artifact. Use when the user asks to refresh, update, rebuild, or republish a convention guide, for example "refresh <con>". Do not use it to add a new convention. Use `add-convention` for that.
---

# Refresh a convention

This skill updates a published guide with new data.
Read `AGENTS.md` first.
Then read and follow `docs/steps/rules.md`.

## 1. Choose the convention

1. List the folders in `data/conventions/`. If there is more than one, ask the user which one to refresh.
2. Read its `convention.json`. Note the preview, the library, the badges, the showcases, and `artifactUrl`.

## 2. Export the notes

Read and follow `docs/steps/export-notes.md`.
Skip this step if the convention has no BGG preview.

## 3. Update the lists

Read and follow `docs/steps/lists.md`.

## 4. Build and fix

1. Read and follow `docs/steps/build-and-fix.md`.
2. Tell the user what "Changes since the last build" reported: the games that were added, removed, or moved.

## 5. Check the page

Read and follow `docs/steps/check-page.md`.

## 6. Republish

1. Read and follow "Republish" in `docs/steps/publish.md`.
2. Read and follow "Hub" in the same file.

## Warnings

- Never change `storageKey`. A new key erases all Seen marks.
- Keep the preview item ids stable.
- Never overwrite a showcase list that a person keeps by hand.

## Done when

- [ ] The notes are exported again, or the convention has no preview.
- [ ] Every library, badge, and showcase list is current, or the user chose to keep it.
- [ ] `build <id>` runs with no error.
- [ ] The user has seen the summary of changes.
- [ ] The page shows the right card count, pins, and thumbnails, and the console has no errors.
- [ ] The guide is republished to the same artifact.
- [ ] The hub is rebuilt and republished.
- [ ] No private data is in a tracked file.
