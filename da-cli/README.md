# da — DeviantArt terminal app
No browser. One-line JSON out. Built 2026-12-13 to stop burning tokens on browser tabs/screenshots.

## One-time setup (user, 2 minutes)
1. deviantart.com/developers/register — register app, OAuth2 Redirect URI exactly: http://localhost:8080/callback
2. Give Muse client_id + client_secret via secure entry (never chat).
3. `DA_CLIENT_ID=... DA_CLIENT_SECRET=... ./da.py auth` — open URL, authorize, paste code. Token auto-refreshes after that.

## Commands
- `da whoami` / `da space` — account + stash storage
- `da drafts` — draft/stash items
- `da submit art.png --title "..." --desc "..." --tags a,b,c --publish` — upload+publish, wiki link + game tags auto-added, capped 30
- `da publish <itemid>` — publish existing draft
- `da journal --title "..." --body "..."` — journal, wiki auto-appended
- `da gallery fedpromptly` — list deviations
- `da fave <id>` / `da comment <id> "..."` / `da whofaved <id>`
- `da edit <id> --title "..." --tags a,b,c` — cleanup retitle/retag

## Token math
Browser run: screenshots + page text every click = tens of thousands of tokens per batch.
CLI run: one command, one JSON line = ~100 tokens. Same work, ~100x cheaper.


## Token averages (2026-12-13)
Per DeviantArt submission:
- Browser (clicking, screenshots + page text every step): ~30,000-80,000 tokens
- Terminal (`da submit`, one command, one JSON line back): ~200-500 tokens

25-comment profile spree: ~300,000+ tokens by browser vs ~5,000 by terminal.
52 submissions in one day by browser was the token burn that prompted this app.
Cap set 2026-12-13: max 5 submissions/day. Terminal must be authorized as @fedpromptly
(not @patreonnsfw) before submissions use it; approval is one-time OAuth in a browser,
all work after that is terminal API calls with no browser.
