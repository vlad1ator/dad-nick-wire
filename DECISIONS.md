# Decisions & assumptions

# 2026-12-22: the "Nick would show a friend" pass

Where this section disagrees with the 2026-12-20 notes below, this one wins.

## Research, and what each finding decided

| Finding | Decision here |
|---|---|
| Teens don't read much, leave slow or dull pages fast, like quizzes, voting and games, and the word "kid" repels them ([NN/g](https://www.nngroup.com/articles/usability-of-websites-for-teenagers/)) | Blurbs are 1–3 short sentences. "A kid" is gone from the footer and banned in the prompt. The page's own weight is about 130 KB. |
| Few readers touch interactive content, and not everything needs it ([Distill](https://distill.pub/2020/communicating-with-interactive-articles/)) | One toy per issue, only in the lead, only if it explains the story. It has to look good untouched. |
| The best explainers put the control on the object itself, with colour-coded parts ([Ciechanowski's Mechanical Watch](https://ciechanow.ski/mechanical-watch/)) | You wind the crank with your finger. Yellow is what you turn, pink is what moves. The caption reacts to what you did. |
| In a four-family trial, a shared activity on a call more than doubled how much separated families talked, and children started more of the calls ([ShareTable](https://www.microsoft.com/en-us/research/?p=187627), abstract only) | The challenge is something to do *on a call*. Each player holds a fact the other needs, so talking is the game. |
| Boys in the study who had a say reported more intrinsic motivation ([PMC12150481](https://pmc.ncbi.nlm.nih.gov/articles/PMC12150481)) | Nick's Pick goes above Dad's and above the editor's lead. |

## A. Stories
- **Fuller text.** The curator reads up to 2,400 characters per story, not 350. Text comes from the feed itself, official patch notes, public READMEs, or the page if its robots.txt allows our user agent and doesn't opt out of AI crawlers. It is used to write a blurb and link, and `data/fulltext/` is gitignored so it's never republished.
- **Pictures.** Every candidate is checked for a real image under 700 KB, hotlinked from the source. Stories without one are dropped if at least 6 remain.
- **Mix.** New sections for PCs & Servers and Builds & Hacks. Still at most 2 per section, enforced in code.
- **One lead**, told in 2–4 paragraphs. Questions went from one per story to at most two per issue, because eight read like a worksheet.
- **Meta-talk** ("the summary doesn't say") is removed in code as well as banned in the prompt.
- **Model calls.** Sonnet and Opus from 5.5 on reject a forced tool call, so the old advice to set Sonnet would have fallen back to the no-AI curator every week. They now get an unforced call, then Haiku, then no AI.

## The Dec 29 special
- The Dec 27 issue was written ahead, but this branch wasn't merged in time, so Sunday's run published its own issue #2. The hand-written one became issue #3, dated Dec 29: stories that ran in #1 or #2 were replaced from the feeds on Dec 28, except the lead.
- It sits in `data/issues/`, so merging publishes it straight away. The source is `data/pinned/2026-12-29.json`.
- Sunday's run on Jan 3 is unaffected. It makes #4 and moves on to the other challenge.
- The archive lists every issue with its picture and stories, and each issue links to it.

## B. Toys
- `wobble` is a cycloidal drive with the real curve geometry. `chaos` (double pendulum) is ready for a future lead; it hasn't been used in an issue yet.
- Toys load when they're about to scroll into view and stop when they leave it. `wobble` waits for you; `chaos` waits too if you have reduced motion on.

## C. Challenges
- **The model no longer invents challenges.** They come from a bank and need a `tested` date. The Minecraft and hand-signal ones are gone.
- **No server.** Players read each other a 4-character code. A check character catches misheard codes and codes from another crate or week, and the physics is deterministic, so both screens show the same lift.
- **Brownout (Dec 27)** was played by script in both roles in two browsers, phone and laptop: 12 co-op lifts and a duel, all matching. That found and fixed: crates nobody could win, stuck lifts that replayed for 18 seconds, a crate half off a phone screen, and a finish that vanished when the phone's address bar moved.
- **Blindprint (next)** got the same treatment. Its first scoring gave random scribble 88/100; it now gives 1–3.
- The times (8 minutes for the duel, 25 for everything) are estimates. No two people have timed it.

## D. Picks and drops
- A small form posts to one database function, so no GitHub account is needed. Off by default. The SQL was tested on a throwaway local Postgres, not the live project.
- Drops only show as plain text with https links.

## E. Reactions
- The limits are applied in code, not left to the model. The "TUNED" line only claims a change that's visible in that issue.
- Reactions have no login, so a stranger with the link could skew them. The worst case is one extra story from a section, so I left that alone.

## Look
- Removed the card grid, the scrolling ticker and the repeated section chips. The yellow tape is now the jump links, named after the stories. Stories run as one torn-off strip in mixed sizes.
- Fonts are self-hosted.

## Second review, Dec 24-25
A fresh reviewer read all the code and ran the Sunday flow in a copy.
- **Dec 27 repeated three stories from issue #1.** Two were swapped for newer ones (the singing 3D printer, the Berlin Wall in a browser). The lead stays, because the toy is built on it, and its first line now says you've met it. From now on code removes stories that already ran, whoever curates.
- **Duel by text.** A duel link carries the sender's settings, and the other player races their arm on every lift, whenever they like. No server: the time is recomputed on the other phone, so it can't be edited. The settings are readable by anyone determined enough to decode them; that's fine between two people.
- Codes now also know the week, and the physics uses its own cosine, because browsers may round theirs differently.
- **Story pictures can't run code.** A hostile picture address could have ended up inside a script. It's now plain data, and non-web links are dropped.
- **The backup issue** skips old stories and link boilerplate. After it publishes, the workflow run is marked failed on purpose: that's how the owner hears about it.
- **Removed:** the robot's guest tracks (filler), and the "nobody's reacted yet" nag. The tapes are hidden while they're empty and there's no way to add to them.
- **The tapes are real players now (Dec 28).** They looked like a player but only linked out. Tapping one opens Spotify's or YouTube's own player inside the cassette. Nothing loads from either before that tap, and the reels turn only while the player reports sound.
- Nick's pick shows an empty slot at the top once posting is switched on.
- **Not taken:** removing reaction steering altogether. It costs nothing while it's quiet, and it was asked for.

## Teen review, two rounds
Two fresh agents saw only phone screenshots.
- **Taken:** toy before the explanation, numbered steps, a duel-only option, a pitch that says what you do, the arm pinned above the sliders on a phone, a crate that lands on the shelf instead of floating, "Higher gearing" for "Taller", "Add" for "Drop", full-colour reactions, better crops.
- **Not taken:** deleting the "TUNED" line (both asked) because showing what reactions changed is the point; it's now half as long. Dropping the cassettes, which both read as Dad's nostalgia: it's half Dad's page. Worth asking Nick.

---

# 2026-12-20: the first build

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
- **Shared via Supabase (set up 2026-12-20).** Project `vlad-personal` (originally created as `dad-nick-wire`, renamed by Vlad) in Vlad's personal org, us-west-1, free plan. Vlad chose to let other personal apps (PM Gym, Brain Feed) share this project later, so the table is `public.wire_reactions` and future apps should use their own schema or prefix, with nothing open to the public key.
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
