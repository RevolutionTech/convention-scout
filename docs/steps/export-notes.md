# Export the BGG notes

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
