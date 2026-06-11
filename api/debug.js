// api/debug.js
// Serverless function to debug outbound fetch connections from Vercel

module.exports = async (req, res) => {
  res.setHeader('Access-Control-Allow-Origin', '*');
  res.setHeader('Content-Type', 'application/json');

  const results = {};

  // Test 1: Fetch HadeethEnc
  try {
    const t0 = Date.now();
    const resHE = await fetch('https://hadeethenc.com/api/v1/hadeeths/one/?id=2962&language=id');
    const elapsed = Date.now() - t0;
    results.hadeethenc = {
      status: resHE.status,
      elapsedMs: elapsed,
      ok: resHE.ok,
      headers: Object.fromEntries(resHE.headers.entries())
    };
  } catch (err) {
    results.hadeethenc = { error: err.message, stack: err.stack };
  }

  // Test 2: Fetch Dorar
  try {
    const t0 = Date.now();
    const resDorar = await fetch('https://dorar.net/dorar_api.json?skey=test', {
      headers: {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Referer": "https://dorar.net/",
        "Connection": "keep-alive"
      }
    });
    const elapsed = Date.now() - t0;
    results.dorar = {
      status: resDorar.status,
      elapsedMs: elapsed,
      ok: resDorar.ok,
      headers: Object.fromEntries(resDorar.headers.entries())
    };
  } catch (err) {
    results.dorar = { error: err.message, stack: err.stack };
  }

  res.status(200).json(results);
};
