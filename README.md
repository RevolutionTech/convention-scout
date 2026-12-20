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

1. Run `python3 build/scout.py new <id>`.
2. Open `data/conventions/<id>/convention.json`. Set the title, dates, and place.
3. Put each map PDF or image in `maps/`. Add the map to `maps` in `convention.json`.
4. For each map, choose a placement rule:
   - `pdf-labels` finds printed booth labels in the PDF.
   - `grid` places numbered blocks on a grid of columns and rows.
   - `points` places keys at positions you measured.
5. Add `textRules`. A text rule turns free text such as "Booth 1234" into a key on a map.
6. Add a BGG preview, a showcase, or a badge if the convention has one (see below).
7. Run `build <id>`, then `hub`.

Everything except the title is optional.
A convention with no preview, no showcase, and no badge builds with zero games.

### Parts of convention.json

- `sources.bggPreview`: the BGG preview `id` and its page `url`.
- `sources.notes`: your interest levels and notes. See "Export notes".
- `sources.overrides`: optional. Maps a preview item id to location text. Use it to fix a wrong location.
- `sources.exhibitors`: optional files that map an exhibitor to its booths. Each entry has a `file` and either a line `pattern` (two groups: name, location) or a `separator`.
- `maps`: each map has `id`, `title`, `source` (`file`, `page`, `scale`), and `placement`.
- `groups`: the order of groups in the list. A group can split one spot group by its `detail`.
- `showcases`: a list of games the convention highlights. Each has a `list` file of `{name, bggId, people}`, a `spot` on a map, and an optional `geeklist` whose entries name booths.
  A game that is not in the preview gets the id `<idPrefix>-<bggId>`.
- `badges`: an attribute that some games have. Each has a `list` file of BGG ids, a filter label, an `icon` (`book` or `star`), and an optional map `spot`.
- `storageKey`: the browser key for the Seen marks. Keep it the same after the first publish. A new key erases the marks.
- `pdf`: the footer text and the file name of the PDF checklist. `{person}` stands for the person.

## Refresh a convention

1. Export your notes again (see below).
2. Edit the showcase lists and badge lists if they changed.
3. Run `python3 build/scout.py build <id>`.
4. Read the output. It lists the games that are not on any map.
5. Fix wrong locations in the overrides file. Run the build again.
6. Run `python3 build/scout.py hub`.
7. Publish the result (see "Publish").

The build caches BGG game data in `cache/<id>/bgg/` and thumbnails in `cache/<id>/thumbs/`.
Delete a cached file to fetch it again.

## Steps you do by hand

### Export notes

BGG shows your notes only to a signed-in browser.
The build cannot read them.

1. Open the preview page on boardgamegeek.com in your own Chrome. Sign in.
2. Open the browser console. Run:
   `fetch('/api/previewnote?previewid=<id>').then(r => r.json())`
3. Save the result as `inputs/bgg-notes.json`, in the form `{"items": [{itemid, priority, notes}, ...]}`.
4. Keep priorities 1 to 3. Priority 4 means "not reviewed" and the build skips it.
5. Write the people for each game in `notes`. Separate people with `/`.

Use the same-origin path.
The host `api.geekdo.com` rejects the request without the site's sign-in header.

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
