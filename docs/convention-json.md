# Fields of convention.json

The file is `data/conventions/<id>/convention.json`.
`build/scout/config.py` reads and checks it.
Paths in the file are relative to the convention folder.
Every example below is modeled on the made-up fixture in `tests/fixtures/demo-con/convention/`.

Only `id` and `title` are required.
A convention with no preview, no showcase, no library, and no badge builds with zero games.

## Top-level fields

```json
{
  "id": "demo-con",
  "title": "Demo Con",
  "subtitle": "A made-up convention",
  "dates": "June 1-3",
  "place": "Nowhere",
  "storageKey": "demo-con:checked",
  "artifactUrl": "<artifact URL, after the first publish>"
}
```

- `id`: must equal the folder name. Use lowercase letters, digits, and dashes.
- `title`: required.
- `subtitle`, `dates`, `place`: free text.
- `storageKey`: the browser key for the Seen marks. The default is `<id>-game-scout:checked`. Keep it the same after the first publish. A new key erases the marks.
- `artifactUrl`: the URL of the published guide. The hub links to it.
- `noLocationGroup`: the list group for games with no spot. The default is `No location yet`.
- `notAHostPattern`: optional regular expression. A location text that matches it is an event area, not an exhibitor name.

## Labels and defaults

All of these are optional.
These are the defaults:

```json
{
  "interestLabels": {"1": "Must Have", "2": "Interested", "3": "Undecided"},
  "availabilityLabels": {"forsale": "For Sale", "demo": "Demo", "preorder": "Preorder"},
  "areaSpot": {"group": "Other areas", "rank": 3}
}
```

- `interestLabels`: the BGG note priorities that the build keeps, and their names.
- `availabilityLabels`: names for the BGG availability values.
- `areaSpot`: the group and sort rank for a location text that matches no map. Such a game gets an off-map spot named by its text.

## pdf

```json
{
  "pdf": {
    "footer": "Demo Con - pin numbers match the checklist.",
    "filename": "Demo Con - {person}.pdf"
  }
}
```

`{person}` stands for the person. `{title}` stands for the title.
The defaults are `Pin numbers match the checklist.` and `{title} - {person}.pdf`.

## sources

```json
{
  "sources": {
    "bggPreview": {"id": 7, "url": "https://example.test/preview/7"},
    "notes": "inputs/bgg-notes.json",
    "overrides": "inputs/overrides.json",
    "exhibitors": [
      {"file": "inputs/exhibitors.txt", "separator": "|"}
    ]
  }
}
```

- `bggPreview`: the BGG preview `id` and its page `url`.
- `notes`: your interest levels and notes. The file has the form `{"items": [{"itemid": "101", "priority": 1, "notes": "Alex/Sam"}]}`. Priority 4 means "not reviewed". The build skips it. Separate people with `/`.
- `overrides`: optional. A file that maps a preview item id to location text, for example `{"104": "Room 2"}`. Use it to fix a wrong location.
- `exhibitors`: optional list of files that map an exhibitor name to its location text. Each entry has a `file` and one of these:
  - `separator`: each line is `<name><separator><location>`, for example `Lantern Games|Booth 1001`.
  - `pattern`: a regular expression with two groups (name, location), matched against each line. Example: `{"file": "inputs/exhibitors.txt", "pattern": "^(.+?)\\s+-\\s+(.+)$"}`.

## maps

```json
{
  "maps": [
    {
      "id": "hall",
      "title": "Main Hall",
      "source": {"file": "maps/hall.pdf", "page": 1, "scale": 2},
      "preferredForExhibitors": true,
      "placement": {"type": "pdf-labels"}
    }
  ]
}
```

- `id`: unique. It cannot be `area` or `showcase`.
- `title`: the name on the page.
- `source.file`: a PDF or an image. `page` (default 1) and `scale` (default 2.6) apply to a PDF.
- `preferredForExhibitors`: optional. When an exhibitor has a booth on this map, the game uses that booth. The exhibitor's other spots are ignored.
- `placement.type`: `pdf-labels`, `grid`, or `points`. Fields follow.

Fields that all three placement types share:

- `group`: the name of the spot group in the list.
- `idPrefix`: the prefix of each spot id.
- `label`: the spot label. `{key}` stands for the key.
- `rank`: the sort order of the group.

### pdf-labels

The source must be a PDF.
The build searches the page for each key as printed text.
It uses the biggest match.

```json
{
  "type": "pdf-labels",
  "group": "Main Hall",
  "idPrefix": "hall",
  "label": "Booth {key}",
  "rank": 0,
  "split": {"x": 0.5, "left": "West", "right": "East"}
}
```

- `split`: optional. A spot left of `x` (a fraction of the page width) gets the detail `left`. Other spots get `right`.

### grid

The first two digits of a key make the block number.
The tens digit is the column.
The units digit is the row.
All positions are pixels of the map image.

```json
{
  "type": "grid",
  "group": "Expo Floor",
  "idPrefix": "expo",
  "label": "Booth {key}",
  "rank": 0,
  "detail": "Block {block}",
  "size": [1000, 800],
  "columns": {"1": 120, "2": 240},
  "rows": {"1": 100, "2": 200},
  "specials": {"10": [60, 40]}
}
```

- `size`: the width and height of the map image in pixels.
- `columns`: the x position of each tens digit.
- `rows`: the y position of each units digit.
- `specials`: optional. Fixed positions for blocks that break the grid.
- `detail`: the spot detail. `{block}` stands for the block number.

### points

The build looks up a key in `points`.
If it finds none, it uses `prefixPoints` for the first character of the key.
All positions are pixels of the map image.

```json
{
  "type": "points",
  "group": "Lounge",
  "idPrefix": "room",
  "label": "Room {key}",
  "rank": 1,
  "size": [100, 50],
  "detailByPrefix": {"1": "Ground", "2": "Upper"},
  "points": {"1": [20, 25]},
  "prefixPoints": {"2": [80, 25]}
}
```

- `size`: the width and height of the map image in pixels.
- `detailByPrefix`: the spot detail for each first character of a key.
- `orderDigits`: optional. How many leading characters of a key set the sort order. The default is the key length.
- `named`: optional. Spots with fixed names, keyed by key: `{"<key>": {"id": "...", "label": "...", "detail": "...", "point": [x, y], "order": 0}}`.

## textRules

```json
{
  "textRules": [
    {"map": "hall", "pattern": "\\bBooth\\s+(\\d{4})\\b", "ignoreCase": true, "keys": ["$1"]}
  ]
}
```

A rule turns a location text into keys on a map.
Rules run in order.

- `map`: a map id. The build fails for an unknown map.
- `pattern`: a regular expression. Each match makes keys.
- `keys`: key templates. `$1` stands for group 1 of the match.
- `ignoreCase`: optional.
- `upper`: optional. Makes each key upper case.
- `onlyIfNoSpotOnMap`: optional. The rule is skipped when an earlier rule already found a spot on the map with this id.

## groups

```json
{
  "groups": [
    {"name": "Main Hall West", "spotGroup": "Main Hall", "detail": "West"},
    {"name": "Main Hall East", "spotGroup": "Main Hall", "detail": "East", "fallback": true},
    {"name": "Lounge"}
  ]
}
```

`groups` sets the order of the groups in the list.
The default is one group for each map `group`, each showcase `spot.group`, and the `areaSpot` group.

- `name`: the heading in the list.
- `spotGroup`: optional. The spot group that this group shows. The default is `name`.
- `detail`: optional. This group shows only spots with this detail.
- `fallback`: optional. This group takes spots whose detail matches no sibling.

## showcases

```json
{
  "showcases": [
    {
      "id": "spotlight",
      "label": "Spotlight",
      "idPrefix": "sp",
      "list": "inputs/spotlight.json",
      "geeklist": {"id": 555, "boothPattern": "\\bBooth\\s+(\\d{4})\\b", "boothText": "Booth {}"},
      "metaTemplate": " + {count} from the spotlight",
      "spot": {
        "group": "Spotlight", "label": "Spotlight", "detail": "By the entrance",
        "map": "lounge", "x": 0.5, "y": 0.5, "order": [2, 0]
      }
    }
  ]
}
```

A showcase is a list of games that the convention highlights.

- `id`: lowercase letters, digits, and dashes. It must be unique.
- `label`: the name on the page.
- `idPrefix`: required. A game that is not in the preview gets the id `<idPrefix>-<bggId>`.
- `list`: a file `{"games": [{"name": "...", "bggId": "9002", "people": ["Jo"]}]}`.
- `geeklist`: optional. The build reads a BGG geeklist. `boothPattern` finds a booth in an entry. `boothText` makes location text. `{}` stands for the match.
- `metaTemplate`: optional. Text for the count of games that only the showcase has. `{count}` stands for the count.
- `spot`: required. The pin for the showcase. `x` and `y` are fractions of the map image. `order` is the sort order.

## library

```json
{
  "library": {
    "source": {"type": "command", "command": ["python3", "local/library_ids.py", "<collection id>"]}
  }
}
```

The library is the convention's own collection of games that people can borrow.
It is optional.
The build turns it into the first badge.
The file is `{"savedAt": "<date>", "bggIds": [1, 2, 3]}`.

These are the defaults. Each field is optional, and a field in `library` replaces its default:

- `id`: `library`. A badge with the id `library` cannot also exist.
- `icon`: `book`.
- `label`: `Game Library`.
- `filterLabel`: `Only games in the Game Library`.
- `list`: `inputs/library.json`.
- `tooltip`, `mapNote`, `spot`: the same as for a badge. See "badges".
- `source`: where the list comes from. See "source of a list".

## source of a list

The `library` and each badge can have a `source`.
The source tells `refresh-lists` how to get the list.
Without a `source`, the list is kept by hand.

```json
{"type": "manual", "note": "Ask the library desk for the new list."}
```

- `manual`: you edit the list file by hand. `note` is optional text. `refresh-lists` prints it with the date of the last save.

```json
{"type": "command", "command": ["python3", "local/library_ids.py", "<collection id>"]}
```

- `command`: an argv list. The command prints `{"bggIds": [1, 2, 3]}` as JSON. `refresh-lists` saves the ids to the list file with today's date.

A command runs only in `python3 build/scout.py refresh-lists <id>`. The build never runs it.
The command runs from the repository root.
It gets the values of the git-ignored `.env` file at the repository root, and the real environment.
Put secrets in `.env`.
Put private helper scripts in `local/`. Git ignores that folder.

## badges

```json
{
  "badges": [
    {
      "id": "loaner",
      "label": "Loaner Shelf",
      "filterLabel": "Only loaner games",
      "icon": "star",
      "list": "inputs/loaners.json",
      "tooltip": "You can borrow this game.",
      "mapNote": "The star pin is the loaner shelf.",
      "spot": {"group": "Lounge", "detail": "Back wall", "map": "lounge", "x": 0.9, "y": 0.1}
    }
  ]
}
```

A badge is an attribute that some games have.

- `id`: lowercase letters, digits, and dashes. It must be unique. Some names are reserved (see `RESERVED_PAYLOAD_KEYS` in `config.py`).
- `list`: a file `{"savedAt": "<date>", "bggIds": [1, 2, 3]}`.
- `source`: optional. See "source of a list".
- `label`, `filterLabel`: the badge name and the filter text.
- `icon`: `book` or `star`. The default is `star`.
- `tooltip`, `mapNote`: optional text.
- `spot`: optional. The pin of the badge on a map. Use `x` and `y` (fractions), or `gridBlock` (a block number) on a `grid` map. `label` is optional.
