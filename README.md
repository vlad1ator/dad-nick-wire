# 📡 The Dad & Nick Wire

A weekly shared feed for a dad on the West Coast and his son on the East Coast. It's about shared curiosity, Veritasium-style, and it is not homework.

**Live site:** https://vlad1ator.github.io/dad-nick-wire/

Every Sunday morning (Pacific), a GitHub Action:

1. **Fetches** live feeds: Minecraft patch notes + Minecraft.net, Satisfactory (Steam), FIRST (FRC/FTC blog + Chief Delphi), LeRobot releases + Hugging Face robotics posts, science YouTube (Veritasium, Steve Mould, Mark Rober, 3Blue1Brown, SmarterEveryDay), and vibecoding/AI tools (Show HN, Simon Willison).
2. **Curates** with Claude: it picks the top ~8, writes teen-friendly blurbs plus a "question to argue about" for each, invents one **30-minute remote build challenge**, and writes **liner notes** for the music swap.
3. **Publishes** a mobile-first static site to GitHub Pages, with an issue archive, an RSS feed and 👍 🤯 🔥 reactions.
4. **Optionally emails** the issue via Resend.

| Desktop | Phone |
|---|---|
| ![Desktop](docs/screenshots/desktop.jpg) | ![Phone](docs/screenshots/mobile.jpg) |

![Build challenge and music swap](docs/screenshots/challenge.jpg)

---

## 🔑 Setup: where the keys go

All secrets live in **GitHub → this repo → Settings → Secrets and variables → Actions**. Nothing secret is ever committed.

Direct link: **https://github.com/vlad1ator/dad-nick-wire/settings/secrets/actions**

| Name | Type | Required? | What it does |
|---|---|---|---|
| `ANTHROPIC_API_KEY` | **Secret** (Secrets tab → *New repository secret*) | Recommended | Claude curation. Without it the Action still publishes using the no-AI fallback curator. |
| `WIRE_MODEL` | Variable (Variables tab) | Optional | Model for weekly curation. Default `claude-haiku-5-5` (cheap). Set `claude-sonnet-5-5` for better writing once credits allow. |
| `WIRE_ABOUT` | Secret | Optional | A private description of you two for Claude (interests, projects). Kept out of the public code. |
| `RESEND_API_KEY` | Secret | Optional | Turns on the weekly email. |
| `WIRE_EMAIL_TO` | Secret | Optional | Comma-separated recipient emails (kept secret so addresses stay out of the public repo). |
| `WIRE_EMAIL_FROM` | Variable | Optional | Sender, e.g. `The Wire <wire@yourdomain.com>`. Default `onboarding@resend.dev`, which only delivers to your own Resend account email until you verify a domain. |

**Step by step for the Claude key:**
1. Open https://github.com/vlad1ator/dad-nick-wire/settings/secrets/actions
2. Click **New repository secret**
3. Name: `ANTHROPIC_API_KEY`. Secret: your key (`sk-ant-...`). Click **Add secret**.
4. Optional check: **Actions → Weekly Wire → Run workflow → mode: `smoke-test`**. That makes ONE tiny Haiku call (20 output tokens) and prints `wire ok`.

**Cost:** one Claude call per week. With Haiku and ~40 candidates, that's roughly 6k input + 2k output tokens, around a cent a week.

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
Hand-edit an issue without any API: write an editor JSON (same shape the model returns, see `data/editor/2026-12-20.json`) and run
`python -m wire.curate --date <date> --editor-json data/editor/<date>.json`.

## 📼 Music swap

Edit [`music.yml`](music.yml) (the ✏️ pencil on github.com works on a phone). Each of you adds up to 3 tracks under the week's Sunday date. Claude writes liner notes about Dad's picks for Nick and about Nick's picks for Dad. Links are Spotify/YouTube searches unless you paste a `url`. If both lists are empty, a 🤖 guest DJ fills in.

## 🔥 Reactions

Reactions are **shared**: tap 🤯 as Dad and Nick sees your "D" badge on his phone. Each reader taps **Reacting as Dad / Nick** once per device.

They're stored in Supabase: project `dad-nick-wire` (ref `bsgpvsoupwrzxzvlwvkg`) in the *vladiator@gmail Org*, table `public.wire_reactions` (schema in [`supabase/schema.sql`](supabase/schema.sql)). The project is meant to be shared with other personal apps, which is why the table has a `wire_` prefix.

The publishable key in [`site.yml`](site.yml) is public by design. Row-level security limits it to reading, adding and removing `👍/🤯/🔥` × `dad/nick` on this one table, and a trigger caps the table at 20,000 rows. To turn shared reactions off, blank `supabase_url` in `site.yml`; reactions then fall back to being saved per device.

## 🙈 Not indexed

Every page carries `<meta name="robots" content="noindex, nofollow, noarchive">` and the site serves a `robots.txt` that disallows all crawlers. Only people with the link should find it. The repo itself is public on GitHub (required for free Pages).

## 🗂 Layout

```
.github/workflows/wire.yml   weekly cron + manual modes + Pages deploy
wire/sources.yml             every feed (edit to add/remove sources)
wire/fetch.py                feeds → data/raw/<date>.json
wire/curate.py               Claude (or mock/fallback) → data/issues/<date>.json
wire/fallback.py             no-API curator + challenge bank
wire/mock.py                 fake Anthropic client for tests/dev
wire/smoke.py                one tiny live Haiku call
wire/build.py                issues → _site/ (Jinja2)
wire/email_issue.py          optional Resend email
templates/ static/           the site
music.yml  site.yml          the two files you'll actually edit
```

See [DECISIONS.md](DECISIONS.md) for the assumptions and trade-offs.
