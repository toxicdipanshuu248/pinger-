/*
 * Cloudflare Worker — Cron Pinger for Render Free Tier
 * 
 * This worker pings both your main bot and the pinger service
 * every 3 minutes using Cloudflare's free cron triggers.
 * 
 * HOW TO DEPLOY:
 * 1. Go to dash.cloudflare.com → Workers & Pages → Create
 * 2. Paste this code
 * 3. Go to Settings → Triggers → Add Cron Trigger: */3 * * * *
 * 4. Set Environment Variables:
 *    - MAIN_BOT_URL = https://dev-premium-hoster.onrender.com/ping
 *    - PINGER_URL   = https://dev-pinger.onrender.com/health
 */

export default {
  // Handle HTTP requests (manual ping)
  async fetch(request, env) {
    const results = await pingAll(env);
    return new Response(JSON.stringify(results, null, 2), {
      headers: { "Content-Type": "application/json" },
    });
  },

  // Handle cron triggers (automatic every 3 min)
  async scheduled(event, env, ctx) {
    ctx.waitUntil(pingAll(env));
  },
};

async function pingAll(env) {
  const urls = [
    env.MAIN_BOT_URL || "",
    env.PINGER_URL || "",
  ].filter(Boolean);

  const results = {};
  for (const url of urls) {
    try {
      const resp = await fetch(url, {
        headers: { "User-Agent": "CF-Worker-Pinger/1.0" },
        signal: AbortSignal.timeout(15000),
      });
      results[url] = { status: resp.status, ok: resp.ok };
    } catch (e) {
      results[url] = { status: "error", message: e.message };
    }
  }

  results._timestamp = new Date().toISOString();
  return results;
}
