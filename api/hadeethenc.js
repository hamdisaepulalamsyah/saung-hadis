// api/hadeethenc.js
// Vercel Serverless Function to proxy and parse HadeethEnc API queries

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

  const { query, id } = req.query;
  if (!query && !id) {
    res.status(400).json({ error: 'Missing "query" or "id" query parameter' });
    return;
  }

  try {
    if (id) {
      // Fetch single hadith detail directly by ID in Indonesian
      const url = `https://hadeethenc.com/api/v1/hadeeths/one/?id=${encodeURIComponent(id)}&language=id`;
      const response = await fetch(url);
      if (!response.ok) {
        res.status(response.status).json({ error: `HadeethEnc API returned status ${response.status}` });
        return;
      }
      const data = await response.json();
      res.status(200).json(data);
      return;
    }

    // Otherwise, search for the hadith phrase
    // Determine search language: Arabic if query contains Arabic text, else Indonesian
    const hasArabic = /[\u0600-\u06FF]/.test(query);
    const searchLang = hasArabic ? 'ar' : 'id';
    
    const searchUrl = `https://hadeethenc.com/api/v1/hadeeths/search/?phrase=${encodeURIComponent(query)}&language=${searchLang}`;
    const searchResponse = await fetch(searchUrl);
    if (!searchResponse.ok) {
      res.status(searchResponse.status).json({ error: `HadeethEnc Search API returned status ${searchResponse.status}` });
      return;
    }

    const searchData = await searchResponse.json();
    const list = Array.isArray(searchData) ? searchData : (searchData.data || []);
    
    if (list.length === 0) {
      res.status(200).json({ data: null, message: 'No matching hadith found' });
      return;
    }

    // Get the first matching hadith ID and fetch its Indonesian details (including Syarah)
    const matchId = list[0].id;
    const detailUrl = `https://hadeethenc.com/api/v1/hadeeths/one/?id=${encodeURIComponent(matchId)}&language=id`;
    
    const detailResponse = await fetch(detailUrl);
    if (!detailResponse.ok) {
      res.status(detailResponse.status).json({ error: `HadeethEnc Detail API returned status ${detailResponse.status}` });
      return;
    }

    const detailData = await detailResponse.json();
    res.status(200).json(detailData);
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
};
