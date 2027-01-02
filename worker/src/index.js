// Daily trigger for the snapshot workflow (hourly until 2027-01-02). GitHub's own schedule was
// unreliable in late 2026, so a Cloudflare cron calls workflow_dispatch instead. No public route: scheduled only.

const API = "https://api.github.com";

export default {
  async scheduled(event, env, ctx) {
    ctx.waitUntil(dispatch(env));
  },
};

async function dispatch(env) {
  const url = `${API}/repos/${env.REPO}/actions/workflows/${env.WORKFLOW}/dispatches`;
  const res = await fetch(url, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${env.GITHUB_TOKEN}`,
      Accept: "application/vnd.github+json",
      "X-GitHub-Api-Version": "2022-11-28",
      "User-Agent": "roblox-snapshots-cron",
    },
    body: JSON.stringify({ ref: env.REF }),
  });
  if (res.status !== 204) {
    // Shows in the Worker's logs; a 401 usually means the token expired.
    throw new Error(`workflow_dispatch failed: ${res.status} ${await res.text()}`);
  }
  console.log(`dispatched ${env.WORKFLOW} on ${env.REPO}@${env.REF}`);
}
