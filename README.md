# 📡 The Dad & Nick Wire

A weekly shared feed for a dad on the West Coast and his son on the East Coast. It's about shared curiosity, Veritasium-style, and it is not homework.

**Live site:** https://vlad1ator.github.io/dad-nick-wire/

Every Sunday morning (Pacific), a GitHub Action:

1. **Fetches** live feeds (Minecraft, Satisfactory, FIRST and Chief Delphi, robot arms, PCs and servers, builds, science, vibecoding), then reads further into each story where the site allows it and finds a real picture.
2. **Curates** with Claude: one lead story told properly, 6 or 7 short ones, and an interactive **toy** in the lead when one fits.
3. **Adds the two-player challenge** from a bank of ones that have been played start to finish. Both players only need a browser.
4. **Adds what you two dropped**: Nick's Pick, Dad's Pick and tracks. Reactions from past weeks shift the mix.
5. **Publishes** to GitHub Pages, and optionally emails the issue via Resend.

| Desktop | Phone |
|---|---|
| ![Desktop](docs/screenshots/desktop.jpg) | ![Phone](docs/screenshots/mobile.jpg) |

![Two-player challenge](docs/screenshots/challenge.jpg)

---

## 🔑 Setup: where the keys go

All secrets live in **GitHub → this repo → Settings → Secrets and variables → Actions**. Nothing secret is ever committed.

Direct link: **https://github.com/vlad1ator/dad-nick-wire/settings/secrets/actions**

| Name | Type | Required? | What it does |
|---|---|---|---|
| `ANTHROPIC_API_KEY` | **Secret** (Secrets tab → *New repository secret*) | Recommended | Claude curation. Without it the Action still publishes using the no-AI fallback curator, then marks the run as failed so GitHub can email you. |
| `WIRE_MODEL` | Variable (Variables tab) | Optional | Model for weekly curation. Default `claude-haiku-5-5`. Set `claude-sonnet-5-6` for better writing. If that model fails, Haiku gets one try, then the no-AI curator. |
| `WIRE_ABOUT` | Secret | Optional | A private description of you two for Claude (interests, projects). Kept out of the public code. |
| `RESEND_API_KEY` | Secret | Optional | Turns on the weekly email. |
| `WIRE_EMAIL_TO` | Secret | Optional | Comma-separated recipient emails (kept secret so addresses stay out of the public repo). |
| `WIRE_EMAIL_FROM` | Variable | Optional | Sender, e.g. `The Wire <wire@yourdomain.com>`. Default `onboarding@resend.dev`, which only delivers to your own Resend account email until you verify a domain. |

**Step by step for the Claude key:**
1. Open https://github.com/vlad1ator/dad-nick-wire/settings/secrets/actions
2. Click **New repository secret**
3. Name: `ANTHROPIC_API_KEY`. Secret: your key (`sk-ant-...`). Click **Add secret**.
4. Optional check: **Actions → Weekly Wire → Run workflow → mode: `smoke-test`**. That makes ONE tiny Haiku call (20 output tokens) and prints `wire ok`.

**Cost:** one call per week, about 21k tokens in and 4–8k out (thinking included). At December 2026 prices that's an estimated half a cent with Haiku 5.5, about 10 cents with Sonnet 5.6 and about 20 cents with Opus 5.6. The real usage is printed in the Action log.

## ▶️ Running it

**From a phone or a browser:** Actions tab → **Weekly Wire** → **Run workflow**, then pick a mode:

| Mode | What happens |
|---|---|
| `full` | fetch → curate → publish (+ email). This is what the Sunday schedule runs. |
| `fetch-only` | pulls feeds into `data/raw/<date>.json` and commits it. No AI, no deploy. |
| `build-only` | re-renders and redeploys the site from existing issues. |
| `smoke-test` | one tiny Claude Haiku call to check the key. |

Pushing a change to `music.yml`, `site.yml`, `templates/`, `static/` or `data/issues/` redeploys the site automatically.

**Locally:**
```bash
pip install -r requirements.txt
python -m wire.fetch --date 2026-12-27            # live feeds → data/raw/
WIRE_MOCK_CLAUDE=1 python -m wire.curate --date 2026-12-27   # fake Claude, costs nothing
python -m wire.build && open _site/index.html
python -m pytest -q                                # offline tests, Claude is mocked
```
**Preview an issue that isn't published** (no API, no database, nothing written to `data/issues/`):
```bash
python -m wire.preview --sample && python -m http.server -d _preview 8000
```
`--sample` adds made-up picks, tracks and reactions. Leave it off to see exactly what will ship.

**Pin an issue:** if `data/pinned/<date>.json` exists, Sunday's run publishes that instead of calling the API. Delete the file to let the model write it.

Hand-edit an issue without any API: write an editor JSON (same shape the model returns, see `data/editor/2026-12-20.json`) and run
`python -m wire.curate --date <date> --editor-json data/editor/<date>.json`.

## 📼 Picks and music

**From a phone, no GitHub account:** open `/drop/` on the site, tap who you are, paste a link, done. A *pick* leads Sunday's page; a *track* goes on your tape. Each of you has a drop code, typed once per phone.

This is **off until you switch it on**:
1. Run [`supabase/drops.sql`](supabase/drops.sql) in the Supabase SQL editor.
2. In the same editor, run the commented-out `insert` at the bottom with your two real codes. Never commit them.
3. Set `drops: true` in [`site.yml`](site.yml).

The public key can read drops but not write them. The only way in is a database function that checks the code (stored as a bcrypt hash) and locks a person's drops for up to 15 minutes after 10 wrong tries.

[`music.yml`](music.yml) still works too: up to 3 tracks each under the week's Sunday date. With posting off and both tapes blank, the section stays hidden.

**The tapes play in the page** when a track has a real Spotify or YouTube link. YouTube plays the whole song; Spotify plays about 30 seconds unless that browser is signed in to Spotify. A track without a link still opens a Spotify search.

## 🎮 Challenges and toys

- **Challenges** live in [`wire/challenges.yml`](wire/challenges.yml). Each needs a `tested` date from someone who played both roles; without one it never runs. The least recently used goes next, and each week's puzzle comes from the issue date.
- **Toys** live in `static/toys/<id>.js` and are listed in [`wire/toys.yml`](wire/toys.yml) with what they explain. Copy `wobble.js` to start a new one.

## 🔥 Reactions

Reactions are **shared**: tap 🤯 as Dad and Nick sees a P1 badge on his phone. Each reader taps **P1 Dad** or **P2 Nick** once per device.

They also **steer the next issue**. Over the last 4 issues, the best-liked section may have 3 stories instead of 2 and goes right after the lead, and a section you both ignored twice is held to 1. The "TUNED" line says what changed, and is hidden until something has.

They're stored in Supabase: project `vlad-personal` (ref `bsgpvsoupwrzxzvlwvkg`) in a personal org, table `public.wire_reactions` (schema in [`supabase/schema.sql`](supabase/schema.sql)). The project is shared with other personal apps, which is why the table has a `wire_` prefix.

The publishable key in [`site.yml`](site.yml) is public by design. Row-level security limits it to reading, adding and removing `👍/🤯/🔥` × `dad/nick` on this one table, and a trigger caps the table at 20,000 rows. To turn shared reactions off, blank `supabase_url` in `site.yml`; reactions then fall back to being saved per device.

## 🙈 Not indexed

Every page carries `<meta name="robots" content="noindex, nofollow, noarchive">` and the site serves a `robots.txt` that disallows all crawlers. Only people with the link should find it. The repo itself is public on GitHub (required for free Pages).

## 🗂 Layout

```
.github/workflows/wire.yml   weekly cron + manual modes + Pages deploy
wire/sources.yml             every feed (edit to add/remove sources)
wire/fetch.py                feeds → data/raw/<date>.json
wire/enrich.py               fuller text (never committed) and a real picture per story
wire/community.py            reactions, picks and tracks, and what they change
wire/curate.py               pinned issue, Claude, or fallback → data/issues/<date>.json
wire/fallback.py             no-AI curator
wire/preview.py              look at an unpublished issue
wire/toys.yml                toys the lead story can use
wire/challenges.yml          two-player challenges that have been played
wire/mock.py                 fake Anthropic client for tests/dev
wire/smoke.py                one tiny live Haiku call
wire/build.py                issues → _site/ (Jinja2)
wire/email_issue.py          optional Resend email
templates/ static/           the site, its toys (static/toys) and games (static/play)
music.yml  site.yml          the two files you'll actually edit
```

See [DECISIONS.md](DECISIONS.md) for the assumptions and trade-offs.
