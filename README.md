# roblox-snapshots

Hourly public-data snapshots of new Roblox games, collected by GitHub Actions.

Everything here comes from Roblox's public, unauthenticated endpoints (current players, visits, favorites, votes, chart positions). The repository is public so its scheduled Actions run without consuming a private-repo minute quota. Do not put anything else here: no keys, no site data, no rankings or candidate lists, no evaluations, no business decisions. Those live in the private ops repository, whose daily workflow reads this repository's snapshots and ranks them there.

## What runs

`.github/workflows/snapshot.yml`, dispatched every hour at :17 UTC by the Cloudflare Worker in `worker/` (verified 2026-12-08), with GitHub's own schedule every 6 hours at :47 as a fallback:

1. `discover`: read Roblox chart sorts (Top Trending, Up and Coming, ...) for candidate universe IDs.
2. `scripts/select_ids.py`: chart IDs plus previously tracked IDs, minus `data/exclude.txt`, keeping only games created within the last 60 days. A game seen for the first time gets one snapshot; if it turns out to be older, it drops out. Games the API has reported missing (deleted or moderated) in 3 runs since their last full snapshot drop out too.
3. `snapshot`: append one row per tracked game to `data/history/<universeId>.jsonl`.
4. Commit and push the changes under `data/` (only the paths in the table below).

The scripts come from the private skills repository (`my-roblox-game-discovery`), checked out with the read-only secret `SKILLS_READ_TOKEN`.

## Data

| Path | Content |
|---|---|
| `data/history/<universeId>.jsonl` | One snapshot per line, append-only. Same format as `roblox-hit-evaluator`'s `HISTORY_JSONL`, so a file can be passed to `evaluate.py derive` directly |
| `data/tracked.txt` | Universe IDs snapshotted hourly |
| `data/exclude.txt` | Universe IDs never snapshotted (edit by hand) |
| `data/discover/latest.json` | Latest chart read |
| `data/errors/YYYY-MM.jsonl` | Failed requests; failures are never written as zeros |

All times are UTC. Missing hours are gaps, not zeros, and cannot be backfilled later.

GitHub does not run hourly schedules reliably: in late November and December 2026 the workflow ran 1–3 times a day, not 24. Treat the history as a few snapshots a day.

## Maintenance

- Do not add games to `data/tracked.txt` by hand: the list is driven by the charts, and a hand-picked ID would show which games are being pursued. Games that need extra tracking are snapshotted in the ops repository.
- `SKILLS_READ_TOKEN` is a fine-grained PAT limited to read-only Contents on the skills repository. Renew it before it expires, or every run fails at checkout.
- The hourly trigger is the Cloudflare Worker in `worker/` (`roblox-snapshots-cron`, cron `17 * * * *`), which calls `workflow_dispatch`. Its secret `GITHUB_TOKEN` is a fine-grained PAT named `roblox-snapshots-cron`, limited to this repository with Actions read and write, **expiring 2027-12-08**. Renew it before then and run `npx wrangler secret put GITHUB_TOKEN` in `worker/`; a 401 in the Worker's logs means it expired.
- GitHub disables scheduled workflows after 60 days without repository activity. The hourly commits should count as activity; if the workflow ever shows as disabled, re-enable it under Actions.
- The history grows by roughly 1–1.5 MB per day. Archive a year at a time if the repository gets large.
