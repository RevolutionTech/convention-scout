# Publish

Each folder `dist/<id>/` is one artifact.
Ask the user before each publish.

## First publish

1. Publish `dist/<id>/` as a **new** private artifact with the claude-artifacts `publish_files` tool. Send `index.html`, `data.json`, `maps/`, and `thumbs/`. The root is `dist/<id>/`.
2. The page makes PDF checklists, so the artifact needs the `downloads` capability. Read `describe_capabilities`. Then call `declare_capabilities`.
3. Put the artifact URL in `artifactUrl` in `convention.json`.

## Republish

1. Get the artifact slug from `artifactUrl`.
2. Call `get_artifact`. Note the live version and the read mode.
3. Call `list_files` for the artifact.
4. Call `publish_files` with the slug, `base_version` (the live version), and `mode: "replace"`. Mode `replace` removes thumbnails that no longer exist. Send every file of `dist/<id>/`.
5. If the read mode is not `owner`, set `shared_live` to the read mode. If the read mode is `public`, also set `artifact_title` to the current title.

## Hub

1. Run `python3 build/scout.py hub`. The hub links to each guide by its `artifactUrl`.
2. Republish `dist/hub/` to the existing hub artifact, with the same steps as "Republish". Find the artifact with `list_artifacts`. If none exists, create one.
