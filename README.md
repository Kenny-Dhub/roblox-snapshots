# roblox-snapshots

Daily public-data snapshots of new Roblox games, collected by GitHub Actions.

Everything here comes from Roblox's public, unauthenticated endpoints (current players, visits, favorites, votes, chart positions). The repository is public so its scheduled Actions run without consuming a private-repo minute quota. Do not put anything else here: no keys, no site data, no rankings or candidate lists, no evaluations, no business decisions. Those live in the private ops repository, which can read this repository's snapshots and rank them there (its daily ranking stopped on 2027-01-02).

## What runs

`.github/workflows/snapshot.yml`, dispatched once a day at 01:17 UTC by the Cloudflare Worker in `worker/`, with GitHub's own schedule once a day at 13:47 UTC as a fallback, so normally two runs a day. It ran hourly until 2027-01-02:

1. `discover`: read Roblox chart sorts (Top Trending, Up and Coming, ...) for candidate universe IDs.
2. `scripts/select_ids.py`: chart IDs plus previously tracked IDs, minus `data/exclude.txt`, keeping only games created within the last 60 days. A game seen for the first time gets one snapshot; if it turns out to be older, it drops out. Games the API has reported missing (deleted or moderated) in 3 runs since their last full snapshot drop out too.
3. `snapshot`: append one row per tracked game to `data/history/<universeId>.jsonl`.
4. Commit and push the changes under `data/` (only the paths in the table below).

The scripts come from the private skills repository (`my-roblox-game-discovery`), checked out with the read-only secret `SKILLS_READ_TOKEN`.

## Data

| Path | Content |
|---|---|
| `data/history/<universeId>.jsonl` | One snapshot per line, append-only. Same format as `roblox-hit-evaluator`'s `HISTORY_JSONL`, so a file can be passed to `evaluate.py derive` directly |
| `data/tracked.txt` | Universe IDs snapshotted on every run |
| `data/exclude.txt` | Universe IDs never snapshotted (edit by hand) |
| `data/discover/latest.json` | Latest chart read |
| `data/errors/YYYY-MM.jsonl` | Failed requests; failures are never written as zeros |

All times are UTC. Gaps in the history are missing readings, not zeros, and cannot be backfilled later.

Density varies: from late November to early December 2026 GitHub ran the schedule only 1–3 times a day; from 2026-12-08 to 2027-01-02 the Worker ran it hourly; since then it is once or twice a day.

## Maintenance

- Do not add games to `data/tracked.txt` by hand: the list is driven by the charts, and a hand-picked ID would show which games are being pursued. Games that need extra tracking are snapshotted in the ops repository.
- `SKILLS_READ_TOKEN` is a fine-grained PAT limited to read-only Contents on the skills repository. Renew it before it expires, or every run fails at checkout.
- The daily trigger is the Cloudflare Worker in `worker/` (`roblox-snapshots-cron`, cron `17 1 * * *`; after changing it, run `npx wrangler deploy` in `worker/`), which calls `workflow_dispatch`. Its secret `GITHUB_TOKEN` is a fine-grained PAT named `roblox-snapshots-cron`, limited to this repository with Actions read and write, **expiring 2027-12-08**. Renew it before then and run `npx wrangler secret put GITHUB_TOKEN` in `worker/`; a 401 in the Worker's logs means it expired.
- GitHub disables scheduled workflows after 60 days without repository activity. The daily commits should count as activity; if the workflow ever shows as disabled, re-enable it under Actions.
- The history grew by roughly 1–1.5 MB per day at the hourly rate, and much less now. Archive a year at a time if the repository gets large.
