/**
 * Climate Radar – proxy (Cloudflare Worker) --(see me if you find this confusing or difficult to follow)
 *
 * Three jobs:
 *   POST /chat/completions  -> forwards to DeepSeek with the key kept on the server
 *   POST /v1/tools/search   -> forwards a DeepSeek Search query (the scan's lookup step)
 *   GET  /feed?url=...       -> fetches an RSS feed (allowed hosts only) so the page
 *                               does not depend on free public relays
 *
 * In Climate Radar, put the Worker URL in both: DeepSeek settings > endpoint,
 * and Sources > Your feed proxy.
 *
 * Setup (about 5 minutes, free tier is enough):
 *   1. npm create cloudflare@latest climate-radar-proxy   (choose "Hello World" Worker)
 *   2. Replace src/index.js with this file.
 *   3. npx wrangler secret put DEEPSEEK_API_KEY           (paste your key)
 *   4. In wrangler.toml add:  [vars]  ALLOWED_ORIGIN = "https://<your-user>.github.io"
 *   5. npx wrangler deploy
 *   6. In Climate Radar > DeepSeek settings, set the endpoint to the Worker URL
 *      and leave the API key empty.
 *
 * Optional: put Cloudflare Access (Zero Trust) in front of the Worker so only
 * your team can use it.
 */
// Feed hosts the proxy may fetch. Add more here if you add sources in ClimateRadar.html.
const FEED_HOSTS = [
  'carbonbrief.org', 'climatechangenews.com', 'theguardian.com', 'feeds.bbci.co.uk', 'e360.yale.edu',
  'insideclimatenews.org', 'grist.org', 'news.mongabay.com', 'desmog.com', 'cleantechnica.com', 'eenews.net',
  'news.un.org', 'enb.iisd.org', 'oilprice.com', 'rigzone.com', 'arabnews.com', 'thenationalnews.com',
  'aljazeera.com', 'news.google.com',
];

export default {
  async fetch(request, env) {
    const origin = request.headers.get('Origin') || '';
    const allowed = env.ALLOWED_ORIGIN || '';
    const cors = {
      'Access-Control-Allow-Origin': allowed || origin,
      'Access-Control-Allow-Methods': 'GET, POST, OPTIONS',
      'Access-Control-Allow-Headers': 'Content-Type',
      'Vary': 'Origin',
    };
    if (request.method === 'OPTIONS') return new Response(null, { headers: cors });

    const url = new URL(request.url);
    if (allowed && origin && origin !== allowed) {
      return new Response('Origin not allowed', { status: 403, headers: cors });
    }

    if (request.method === 'GET' && url.pathname.endsWith('/feed')) {
      let target;
      try { target = new URL(url.searchParams.get('url')); } catch (e) {
        return new Response('Bad url', { status: 400, headers: cors });
      }
      const host = target.hostname.replace(/^www\./, '');
      if (target.protocol !== 'https:' || !FEED_HOSTS.some(h => host === h || host.endsWith('.' + h))) {
        return new Response('Host not allowed', { status: 403, headers: cors });
      }
      const r = await fetch(target.toString(), {
        headers: { 'User-Agent': 'Mozilla/5.0 (compatible; ClimateRadarProxy/1.0)', Accept: 'application/rss+xml, application/xml, text/xml, */*' },
        cf: { cacheTtl: 600, cacheEverything: true },
      });
      return new Response(r.body, { status: r.status, headers: { ...cors, 'Content-Type': 'application/xml; charset=utf-8' } });
    }
    if (request.method === 'POST' && url.pathname.endsWith('/v1/tools/search')) {
      const body = await request.json();
      const query = String(body.query || '').slice(0, 2000);
      if (!query) return new Response('Missing query', { status: 400, headers: cors });
      const count = Math.max(1, Math.min(Number(body.count) || 10, 50));
      const upstream = await fetch('https://api.deepseek.com/v1/tools/search', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Authorization: 'Bearer ' + env.DEEPSEEK_API_KEY },
        body: JSON.stringify({ query, count }),
      });
      return new Response(upstream.body, { status: upstream.status, headers: { ...cors, 'Content-Type': 'application/json' } });
    }
    if (request.method !== 'POST' || !url.pathname.endsWith('/chat/completions')) {
      return new Response('Not found', { status: 404, headers: cors });
    }
    // Only forward the fields the page uses, and cap output size.
    const body = await request.json();
    const safe = {
      model: ['deepseek-flash', 'deepseek-v4-pro'].includes(body.model) ? body.model : 'deepseek-flash',
      messages: body.messages,
      temperature: body.temperature,
      max_tokens: Math.min(Number(body.max_tokens) || 1500, 6000),
      thinking: body.thinking,
      response_format: body.response_format,
      stream: false,
    };

    const upstream = await fetch('https://api.deepseek.com/chat/completions', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Authorization: 'Bearer ' + env.DEEPSEEK_API_KEY },
      body: JSON.stringify(safe),
    });
    return new Response(upstream.body, {
      status: upstream.status,
      headers: { ...cors, 'Content-Type': 'application/json' },
    });
  },
};

