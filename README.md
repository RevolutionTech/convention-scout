# Convention Scout

Convention Scout builds a web guide for a board game convention.
The guide lists the games you want to see.
It shows where each game is on the convention maps.
It makes a PDF checklist for each person in your group.

The code knows nothing about one convention.
Each convention has its own folder of data.
This repository is public, so the data folder stays out of git.

You need macOS, Python 3.13, and `swift`.
The build uses only the Python standard library.
`AGENTS.md` lists the files of the repository and the commands for tests.

Run these commands from the repository folder:

```
python3 build/scout.py new <id>          create an empty convention folder
python3 build/scout.py build <id>        build dist/<id>/
python3 build/scout.py build-all         build every convention
python3 build/scout.py hub               build dist/hub/
```

## Add a convention

Ask Claude Code to add a convention, for example "add <convention name> <year>".
The `add-convention` skill (`.claude/skills/add-convention/SKILL.md`) guides you.
It also walks you through the steps you do by hand.
`.claude/skills/add-convention/reference.md` lists the fields of `convention.json`.

## Refresh a convention

1. Export your notes again. Step 3 of the `add-convention` skill shows how.
2. Edit the showcase lists and badge lists if they changed.
3. Run `python3 build/scout.py build <id>`.
4. Read the output. It lists the games that are not on any map.
5. Fix wrong locations in the overrides file. Run the build again.
6. Run `python3 build/scout.py hub`.
7. Publish the result (see "Publish").

The build caches BGG game data in `cache/<id>/bgg/` and thumbnails in `cache/<id>/thumbs/`.
Delete a cached file to fetch it again.

## Steps you do by hand

### Badge lists

A badge list is a JSON file: `{"savedAt": "<date>", "bggIds": [1, 2, 3]}`.
You can write it by hand.
You can also save it from a database query.
Here is a generic example for a table of collections:

```sql
select g.bgg_id
from <schema>.collection_games cg
join <schema>.games g on g.id = cg.game_id
where cg.collection_id = <collection id>
```

The build matches games by BGG id only.
A different edition with the same name does not match.

### BGG endpoint names

BGG renamed endpoints before.
`geekpreviewitems` became `previewitem`.
`listitems` became `listitem`.
If a build fails with a 404, open the page in a browser.
Look for the new endpoint name in the network requests.
Then change the URL in `build/scout/sources/`.

### Publish

Each folder `dist/<id>/` is one artifact.
Upload `index.html` and every file next to it, with `dist/<id>/` as the root.
Put the artifact URL in `artifactUrl` in `convention.json`.
Then run `hub` again.
The hub page links to each artifact by that URL.
Upload `dist/hub/` as the hub artifact.
