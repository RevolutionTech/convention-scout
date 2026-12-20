# Agent guide

## Project Overview

Convention Scout builds one static guide page for each board game convention.
It reads a BGG preview, your notes, and the convention maps.
It also builds a hub page that links to every guide.
See `README.md` for how a person adds, refreshes, and publishes a convention.

Design rule: `app/` and `build/` hold no facts about one convention.
Every convention fact lives in `data/conventions/<id>/convention.json`.
The build passes these facts to the page in the `config` object of `data.json`.

This repository is public.
`data/`, `cache/`, `dist/`, `tests/golden/`, `.env`, and `local/` are ignored by git.
They hold private names, notes, and maps and images from other people.

Rules:

- Never commit those folders.
- Never commit a real person's name.
- Keep convention text out of `app/` and `build/`. `tests/test_entanglement.py` enforces this.
- Use only the Python standard library.
- Use macOS `swift` and `sips` for the PDF and image helpers.
- Never use the network in a test.
- Only `refresh-lists` runs local commands. Only `http.py` uses the network from build code.

## Repo Structure

```
.claude/skills/
  add-convention/SKILL.md      skill that guides a person through adding a convention
  refresh-convention/SKILL.md  skill that guides a person through refreshing a convention
docs/
  convention-json.md  the fields of convention.json, with examples
  steps/              steps that both skills share
    rules.md          rules for both skills
    export-notes.md   export the BGG notes
    lists.md          showcase lists, the library list, and badge lists
    build-and-fix.md  build, fix locations, cache, BGG endpoint names
    check-page.md     check the page in a browser
    publish.md        first publish, republish, and the hub
app/
  detail.html        page for one convention; the script is inline and reads data.json
  hub.html           page that lists all conventions; reads conventions.json
build/
  scout.py           command line: new, build, build-all, hub, refresh-lists
  find.swift         finds printed labels on a PDF page (macOS)
  render_page.swift  renders a PDF page to a PNG (macOS)
  scout/
    build_convention.py  builds one convention: joins all sources, writes dist/<id>/
    config.py            reads and checks convention.json, fills in defaults; turns `library` into a badge
    lists.py             refresh-lists: runs the list commands and saves the id lists
    changes.py           compares two builds; prints "Changes since the last build"
    scaffold.py          writes the empty convention folder for `new`
    hub.py               writes dist/hub/ from all convention folders
    http.py              the only code that uses the network; also replays recorded answers
    locate.py            turns a location text into spot keys
    exhibitors.py        reads exhibitor files; matches a publisher to an exhibitor
    merge.py             joins duplicate preview entries of one game
    map_images.py        renders a map to a JPEG (swift for PDF, sips for JPEG)
    text.py              text helpers: split people, strip HTML, normalize company names
    placement/
      spots.py           the shape of a spot
      text_rules.py      turns free text into (map, key) pairs with the textRules
      pdf_labels.py      places spots at labels found in a PDF
      grid.py            places numbered blocks on a grid of columns and rows
      points.py          places spots at measured positions
    sources/
      bgg_preview.py     fetches the items of a BGG preview
      thing.py           fetches and caches BGG game data
      geeklist.py        reads booth texts from the entries of a geeklist
      notes.py           reads your notes and the location overrides
      showcase.py        reads a showcase list; adds its games
      id_list.py         reads a badge list of BGG ids
tests/
  fixtures/print_ids.py  fake list command that prints BGG ids
  cli_helpers.py         temporary workspace, runs scout.py, skip conditions
  page_harness.js        runs a page script on a fake DOM (node); prints the HTML it wrote
  test_entanglement.py   fails when app/, build/, docs/, or the skills name a convention
  test_fixture_convention.py  full build of the fixture convention and replay misses
  test_lists.py          the library setting and refresh-lists
  test_changes.py        the change report of a build
  test_hub.py            hub entries
  test_new_and_empty.py  `new`, and builds with no data
  test_pages.py          both pages, rendered with the fake DOM
  test_golden_paxu.py    build from a private recording; compares with the expected data
  fixtures/demo-con/
    convention/          made-up convention.json, inputs/, and maps/
    http/                recorded answers; index.json maps each URL to a file here
```

Ignored folders:

```
data/conventions/<id>/
  convention.json    all facts about the convention
  inputs/            notes, lists, exhibitor files
  maps/              map PDFs or images
.env                 local secrets for the refresh-lists commands (repository root)
local/               private helper scripts (repository root)
cache/<id>/          downloaded and rendered files
dist/<id>/           the finished guide
dist/hub/            the finished hub
tests/golden/<id>/   private recording of one real build
```

## Key Commands

Run all commands from the repository root.

```
python3 build/scout.py new <id>        create an empty convention folder
python3 build/scout.py build <id>      build dist/<id>/
python3 build/scout.py build-all       build every convention
python3 build/scout.py hub             build dist/hub/
python3 build/scout.py refresh-lists <id>  run the list commands; save the library and badge lists
```

`refresh-lists` accepts `--root <dir>`.
The commands run in that folder, and its `.env` file feeds them.
The default is the repository root.

Put `--data-dir`, `--cache-dir`, and `--dist-dir` after the subcommand.
Their defaults are `data/`, `cache/`, and `dist/`.

`build` and `build-all` accept `--http-replay <dir>`.
The build then reads `<dir>/index.json`, which maps each URL to a file in `<dir>`.
The build fails with `No recorded response` for a URL that is not in the index.
In this mode the build never uses the network.

Run all tests:

```
python3 -m unittest discover -s tests
```

Run one test module:

```
python3 -m unittest discover -s tests -p test_hub.py
```

Some tests skip themselves:

- `test_golden_paxu.py` needs the private `tests/golden/paxu-2026/` and `data/conventions/paxu-2026/convention.json`.
- Build tests need `swift` and `sips` (macOS).
- Page tests need `node`.

Check the syntax of the inline page script:

```
python3 -c "import re,sys; sys.stdout.write(re.search(r'<script>\n(.*?)</script>', open('app/detail.html').read(), re.S).group(1))" | node --check -
```

If `tests/golden/` exists, build PAXU offline from the recording:

```
python3 -I build/scout.py build paxu-2026 --http-replay tests/golden/paxu-2026/http
```

This command also needs `data/conventions/paxu-2026/` and the cached BGG data in `cache/paxu-2026/`.
