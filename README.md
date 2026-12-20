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
python3 build/scout.py new <id>             create an empty convention folder
python3 build/scout.py build <id>           build dist/<id>/
python3 build/scout.py build-all            build every convention
python3 build/scout.py hub                  build dist/hub/
python3 build/scout.py refresh-lists <id>   run the commands that save the library and badge lists
```

The git-ignored `.env` file holds local secrets for the `refresh-lists` commands.
The git-ignored `local/` folder holds your private helper scripts.

## Add a convention

Ask Claude Code to add a convention, for example "add <convention name> <year>".
The `add-convention` skill (`.claude/skills/add-convention/SKILL.md`) guides you.
It also walks you through the steps you do by hand.

## Refresh a convention

Ask Claude Code to refresh a convention, for example "refresh <convention name>".
The `refresh-convention` skill (`.claude/skills/refresh-convention/SKILL.md`) guides you.

## Work by hand

Both skills share these files.
You can read them as a manual:

- `docs/convention-json.md`: the fields of `convention.json`.
- `docs/steps/export-notes.md`: export your BGG notes.
- `docs/steps/lists.md`: showcase lists, the library list, and badge lists.
- `docs/steps/build-and-fix.md`: build, fix locations, cache, and BGG endpoint names.
- `docs/steps/check-page.md`: check the page in a browser.
- `docs/steps/publish.md`: publish the guide and the hub.
