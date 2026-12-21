# Decisions & assumptions

Built autonomously on 2026-12-20. Each entry gives what was decided and why, so any of it can be undone.

## Status

| Item | Status |
|---|---|
| Issue #1 generated from **live feeds** and published | ✅ Done. 14 of 15 feeds fetched live on GitHub Actions (run 50717715427); site is live on GitHub Pages. |
| Issue #1 curation | ✅ Written by Claude **in the build chat**, not via the API (no credits spent). Saved as `data/editor/2026-12-20.json` and run through the same `assemble()` code path the API output uses. The issue's colophon says `curated_by: Claude (in chat, no API spend)`. |
| **Live end-to-end run with the Claude API** | ✅ Done 2026-12-20 (run 50731172460): live feeds → `claude-haiku-5-5` → published. 8,113 in / 2,102 out tokens. It replaced the hand-curated #1 (still saved in `data/editor/2026-12-20.json`). |
| Smoke test (one tiny Haiku call) | ✅ Passed 2026-12-20 on GitHub Actions (run 50722912928): `claude-haiku-5-5` replied `wire ok`, 20 in / 6 out tokens. The `ANTHROPIC_API_KEY` secret works. |

## Reuse (Step 1 research)

I looked at the existing "RSS → LLM → static site on GitHub Actions" projects: **RSS-GPT** (yinan-c), **FeedMe** (Seanium), **osmosfeed**, **Bubo Reader** (georgemandis), **rssdigest**, **DayBrief**, **feed-summarizer**.
- They all validate the same architecture (cron in Actions, commit data back, Pages for hosting), and I copied that pattern, including RSS-GPT's commit-the-data-back step and Bubo's categories-in-a-config-file plus template idea.
- I **did not fork** any of them. Each one summarizes every item in a feed reader UI, while the Wire needs editorial selection (8 of ~40), a generated challenge, a music swap and reactions. A fork would have meant deleting most of it and fighting its templates. The custom code is ~600 lines of Python on battle-tested libraries (`feedparser`, `Jinja2`, `anthropic`, `requests`).

## Feeds (chosen exact sources)
- Minecraft: official launcher patch-notes JSON (`launchercontent.mojang.com/v2/javaPatchNotes.json`, includes snapshots and release candidates), linked to minecraft.wiki pages, plus Minecraft.net's RSS.
- Satisfactory: Steam News API (appid 526870), not scraping.
- FIRST: FIRST Community Blog RSS (FRC + FTC posts, official) + Chief Delphi "top this week" (where the real FRC mechanism and CAD talk happens). **Dropped r/FTC**: Reddit returns 404 to GitHub's runners.
- LeRobot: GitHub releases Atom + Hugging Face blog filtered to robotics keywords.
- Science: YouTube channel RSS for Veritasium, Steve Mould, Mark Rober, 3Blue1Brown, SmarterEveryDay. Claude picks the best one or two. Note that YouTube feeds include Shorts and sponsor-heavy uploads, so the curator is told to skip ads.
- Vibecode/AI: Show HN (100+ points, via hnrss.org) + Simon Willison.
- Every source has a lookback window and an item cap. A failing feed is logged in the issue's colophon and skipped, never fatal. Duplicate titles across feeds are removed.

## Claude usage & cost (per your budget note)
- **Default weekly model: `claude-haiku-5-5`**, one call per issue, `max_tokens` 3000. Override with the `WIRE_MODEL` repo variable.
- Tests use `wire/mock.py`. The test suite also patches `anthropic.Anthropic` to raise, so an accidental real call fails loudly instead of spending money.
- `WIRE_MOCK_CLAUDE=1` gives a canned response for local dev.
- If there's no key or the call fails (bad JSON, API error), the **fallback curator** publishes anyway: round-robin picks across sections, feed summaries as blurbs, and a rotating bank of 4 hand-written challenges. Sunday never fails silently.
- If the model invents an item id, that item is dropped.

## Hosting & privacy
- Repo `vlad1ator/dad-nick-wire` is **public**, because GitHub Pages on a free plan requires it. The build session couldn't create repos via API, so it was created in your signed-in browser.
- Because it's public, the site and repo contain **no surnames, ages, schools or cities**. Only "Dad" and "Nick", and "PT ⇄ ET". The curator prompt in the public code describes the readers generically. For a richer persona (age, the arm you built, etc.), put it in an optional `WIRE_ABOUT` repo **secret**: it's sent to Claude but never committed.
- Secrets live only in Actions secrets. `.gitignore` covers `.env*`. Email recipients are a secret too.

## Reactions
- **Shared via Supabase (set up 2026-12-20).** Project `vlad-personal` (originally created as `dad-nick-wire`, renamed by Vlad) in Vlad's personal org (vladiator@gmail), us-west-1, free plan. Vlad chose to let other personal apps (PM Gym, Brain Feed) share this project later, so the table is `public.wire_reactions` and future apps should use their own schema or prefix, with nothing open to the public key.
- Uses the new `sb_publishable_` key (sent only as `apikey`, not as a Bearer token).
- Anyone with the site can add or remove reactions (no login). The constraints keep junk out, and a trigger caps the table at 20,000 rows. Supabase's security advisor reported no issues after setup.
- Bug found and fixed while wiring this up: the inline config JSON was being HTML-escaped inside `<script>`, so the page silently ran in device-only mode. A test now covers it.

## Discoverability
- Pages are `noindex, nofollow, noarchive`, and `robots.txt` disallows everything. The repo stays public because free GitHub Pages requires it. It contains no surnames, ages, school or city.

## Music swap
- No Spotify API in V1. Links are Spotify/YouTube **search** URLs, or a pasted `url`.
- I didn't invent picks for either of you. Issue #1 shows both tapes blank with a prompt, plus a clearly labeled 🤖 Guest DJ set (C418 "Sweden", Kraftwerk "The Robots", Daft Punk "Harder, Better, Faster, Stronger").
- Liner notes are only generated for a person who actually picked something.

## Schedule
- Cron `17 16 * * 0` = Sundays 8:17am PST / 9:17am PDT. GitHub cron is UTC-only. I used an off-:00 minute because :00 runs get delayed.
- Scheduled workflows in a repo with no activity for 60 days get auto-disabled by GitHub. Weekly data commits prevent that.

## Design
- Dark "wire service meets arcade" look: giant two-tone masthead (Dad = teal, Nick = pink), yellow news ticker, chunky cards with hard offset shadows in each section's color, a blueprint-style challenge card with a working 30:00 timer, and cassette-tape music cards. Mobile-first and `prefers-reduced-motion` respected.
- Fonts: Bricolage Grotesque + JetBrains Mono (Google Fonts).

## Lessons from the first live runs
- An unset repo variable reaches the job as an empty string, so `WIRE_MODEL=""` broke the model name. Fixed with `or DEFAULT_MODEL`, plus a test.
- Haiku twice returned invalid JSON. The prompt's example contained `//` comments, which encouraged that. Fixed by forcing a `publish_issue` **tool call with a JSON schema**, so the API returns structured input. Those 2 failed runs each cost about a cent and fell back to the no-AI curator.
- The first good run put 4 FIRST items in one issue and leaked phrases like "the summary is short". There's now a hard cap of 2 items per section (enforced in code) and a rule against talking about its inputs.
- YouTube RSS returns intermittent 503s to GitHub runners. Fetch now retries twice; a missing channel just means fewer science candidates that week.
