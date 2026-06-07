// api/dorar.js
// Vercel Serverless Function to proxy and parse Dorar.net Hadith API queries

module.exports = async (req, res) => {
  // Enable CORS
  res.setHeader('Access-Control-Allow-Credentials', true);
  res.setHeader('Access-Control-Allow-Origin', '*');
  res.setHeader('Access-Control-Allow-Methods', 'GET,OPTIONS,PATCH,DELETE,POST,PUT');
  res.setHeader(
    'Access-Control-Allow-Headers',
    'X-CSRF-Token, X-Requested-With, Accept, Accept-Version, Content-Length, Content-MD5, Content-Type, Date, X-Api-Version'
  );

  if (req.method === 'OPTIONS') {
    res.status(200).end();
    return;
  }

  const { value } = req.query;
  if (!value) {
    res.status(400).json({ error: 'Missing "value" query parameter' });
    return;
  }

  try {
    const url = `https://dorar.net/dorar_api.json?skey=${encodeURIComponent(value)}`;
    const response = await fetch(url, {
      headers: {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Safari/537.36",
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "ar,en;q=0.9",
        "Referer": "https://dorar.net/",
      }
    });

    if (!response.ok) {
      res.status(response.status).json({ error: `Dorar API returned status ${response.status}` });
      return;
    }

    const data = await response.json();
    if (!data.ahadith || !data.ahadith.result) {
      res.status(200).json({ data: [] });
      return;
    }

    const parsed = parseDorarHtml(data.ahadith.result);
    res.status(200).json({ data: parsed });
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
};

function parseDorarHtml(html) {
  const decodeHtml = (str) => {
    return str
      .replace(/&quot;/g, '"')
      .replace(/&amp;/g, '&')
      .replace(/&lt;/g, '<')
      .replace(/&gt;/g, '>')
      .replace(/&#39;/g, "'")
      .replace(/&nbsp;/g, ' ');
  };

  const hadithRegex = /<div class="hadith"[^>]*>([\s\S]*?)<\/div>/gi;
  const infoRegex = /<div class="hadith-info">([\s\S]*?)<\/div>/gi;

  const hadiths = [];
  const infos = [];

  let match;
  while ((match = hadithRegex.exec(html)) !== null) {
    hadiths.push(match[1]);
  }
  while ((match = infoRegex.exec(html)) !== null) {
    infos.push(match[1]);
  }

  const results = [];
  const count = Math.min(hadiths.length, infos.length);

  for (let i = 0; i < count; i++) {
    const rawHadith = hadiths[i];
    // Strip the number prefix like "1 - "
    const cleanHadith = rawHadith.replace(/^\d+\s*-\s*/, '').replace(/<[^>]*>/g, '').trim();

    const infoBlock = infos[i];

    const extractField = (label) => {
      const fieldRegex = new RegExp(`<span class="info-subtitle">${label}:<\\/span>([\\s\\S]*?)(?=<span class="info-subtitle"|$)`, 'i');
      const m = infoBlock.match(fieldRegex);
      if (m) {
        return decodeHtml(m[1].replace(/<[^>]*>/g, '').replace(/\s+/g, ' ').trim());
      }
      return '';
    };

    const rawi = extractField('الراوي');
    const mohdith = extractField('المحدث');
    const book = extractField('المصدر');
    const numberOrPage = extractField('الصفحة أو الرقم');
    const grade = extractField('خلاصة حكم المحدث');

    results.push({
      hadith: decodeHtml(cleanHadith),
      rawi,
      mohdith,
      book,
      numberOrPage,
      grade
    });
  }

  return results;
}
