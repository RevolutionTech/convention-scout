# Showcase lists, library list, and badge lists

The build matches games by BGG id only.
A different edition with the same name does not match.

## Showcase lists

A showcase list is `{"games": [{"name": "...", "bggId": "...", "people": ["..."]}]}`.
A person keeps it by hand.
Never overwrite a showcase list.
For new games, ask the user for the names and people.

To find a BGG id, use a same-origin fetch in the user's signed-in browser: `fetch('/search/boardgame?q=<name>')`.
Scripts get blocked, so do not call BGG from the shell.

## Library list and badge lists

The library list and each badge list is `{"savedAt": "<date>", "bggIds": [1, 2, 3]}`.
Read the `source` of each one in `convention.json`. See `docs/convention-json.md`.

- No `source`, or a `manual` source: show the `note` (if any) and `savedAt` to the user. Ask whether to update the list. If yes, edit the file with the ids the user gives.
- A `command` source: run `python3 build/scout.py refresh-lists <id>`. Read the output. It tells how many games each list has now.

If a command needs a secret, the user puts it in the `.env` file at the repository root.
Claude never asks for the secret, never reads it, and never writes it.

## Example: a list from a database query

You can save a list from a database query.
Here is a generic example for a table of collections:

```sql
select g.bgg_id
from <schema>.collection_games cg
join <schema>.games g on g.id = cg.game_id
where cg.collection_id = <collection id>
```
