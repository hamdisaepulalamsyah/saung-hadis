// api/dorar.js
// Vercel Serverless Function to proxy and parse Dorar.net Hadith API queries & explanations
const fs = require('fs');
const path = require('path');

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

  const { value, sharhQuery, sharhId } = req.query;

  // Header configuration to bypass potential Cloudflare blocks
  const dorarHeaders = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
    "Accept-Language": "ar,en-US;q=0.7,en;q=0.3",
    "Referer": "https://dorar.net/",
    "Connection": "keep-alive"
  };

  try {
    // Case 1: Fetch and translate explanation directly by sharhId
    if (sharhId) {
      const url = `https://dorar.net/hadith/sharh/${encodeURIComponent(sharhId)}`;
      const response = await fetch(url, { headers: dorarHeaders });
      
      if (!response.ok) {
        res.status(response.status).json({ error: `Dorar Sharh page returned status ${response.status}` });
        return;
      }
      
      const html = await response.text();
      const rawSharhHtml = extractSharhText(html);
      
      if (!rawSharhHtml) {
        res.status(200).json({ sharh_ar: null, sharh_id: null, message: "Sharh text container not found in HTML" });
        return;
      }
      
      const cleanSharhAr = cleanHtmlText(rawSharhHtml);
      
      // Attempt to translate via Gemini AI
      const apiKey = getGeminiApiKey();
      if (!apiKey) {
        res.status(200).json({
          sharh_ar: cleanSharhAr,
          sharh_id: null,
          error: "Gemini API key is not configured."
        });
        return;
      }
      
      try {
        const translation = await translateArabicToIndonesian(apiKey, cleanSharhAr);
        res.status(200).json({
          sharh_ar: cleanSharhAr,
          sharh_id: translation
        });
      } catch (transErr) {
        res.status(200).json({
          sharh_ar: cleanSharhAr,
          sharh_id: null,
          error: `Gagal menerjemahkan: ${transErr.message}`
        });
      }
      return;
    }

    // Case 2: Fetch explanation by searching hadith query text first
    if (sharhQuery) {
      const searchUrl = `https://dorar.net/dorar_api.json?skey=${encodeURIComponent(sharhQuery)}`;
      const response = await fetch(searchUrl, {
        headers: {
          ...dorarHeaders,
          "Accept": "application/json, text/plain, */*"
        }
      });
      
      if (!response.ok) {
        res.status(response.status).json({ error: `Dorar search returned status ${response.status}` });
        return;
      }
      
      const data = await response.json();
      if (!data.ahadith || !data.ahadith.result) {
        res.status(200).json({ sharh_ar: null, sharh_id: null, message: "Hadith not found in Dorar search" });
        return;
      }
      
      const parsedResults = parseDorarHtml(data.ahadith.result);
      const bestMatch = parsedResults.find(item => item.sharhId) || parsedResults[0];
      
      if (!bestMatch || !bestMatch.sharhId) {
        res.status(200).json({ sharh_ar: null, sharh_id: null, message: "No sharh ID found for this Hadith" });
        return;
      }
      
      // Now fetch and parse the explanation for the matched ID
      const pageUrl = `https://dorar.net/hadith/sharh/${encodeURIComponent(bestMatch.sharhId)}`;
      const pageResponse = await fetch(pageUrl, { headers: dorarHeaders });
      
      if (!pageResponse.ok) {
        res.status(pageResponse.status).json({ error: `Dorar Sharh page returned status ${pageResponse.status}` });
        return;
      }
      
      const pageHtml = await pageResponse.text();
      const rawSharhHtml = extractSharhText(pageHtml);
      
      if (!rawSharhHtml) {
        res.status(200).json({ sharh_ar: null, sharh_id: null, message: "Sharh text container not found in HTML" });
        return;
      }
      
      const cleanSharhAr = cleanHtmlText(rawSharhHtml);
      
      // Attempt to translate via Gemini AI
      const apiKey = getGeminiApiKey();
      if (!apiKey) {
        res.status(200).json({
          sharh_ar: cleanSharhAr,
          sharh_id: null,
          error: "Gemini API key is not configured."
        });
        return;
      }
      
      try {
        const translation = await translateArabicToIndonesian(apiKey, cleanSharhAr);
        res.status(200).json({
          sharh_ar: cleanSharhAr,
          sharh_id: translation
        });
      } catch (transErr) {
        res.status(200).json({
          sharh_ar: cleanSharhAr,
          sharh_id: null,
          error: `Gagal menerjemahkan: ${transErr.message}`
        });
      }
      return;
    }

    // Case 3: Standard search query (returning list of evaluations + sharhIds)
    if (!value) {
      res.status(400).json({ error: 'Missing "value", "sharhQuery", or "sharhId" query parameter' });
      return;
    }

    const url = `https://dorar.net/dorar_api.json?skey=${encodeURIComponent(value)}`;
    const response = await fetch(url, {
      headers: {
        ...dorarHeaders,
        "Accept": "application/json, text/plain, */*"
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

// --- HELPER PARSING FUNCTIONS ---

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

    // Extract sharhId link if present
    const sharhMatch = infoBlock.match(/\/hadith\/sharh\/(\d+)/) || rawHadith.match(/\/hadith\/sharh\/(\d+)/);
    const sharhId = sharhMatch ? sharhMatch[1] : '';

    results.push({
      hadith: decodeHtml(cleanHadith),
      rawi,
      mohdith,
      book,
      numberOrPage,
      grade,
      sharhId
    });
  }

  return results;
}

function extractSharhText(html) {
  // Find where class="sharh-text" starts
  const match = html.match(/class="sharh-text"[^>]*>([\s\S]*)/i);
  if (!match) {
    const matchAlt = html.match(/class="explanation"[^>]*>([\s\S]*)/i) || html.match(/id="sharh-text"[^>]*>([\s\S]*)/i);
    if (!matchAlt) return '';
    return extractOuterDivContent(matchAlt[1]);
  }
  return extractOuterDivContent(match[1]);
}

function extractOuterDivContent(htmlSnippet) {
  let openDivs = 1;
  let index = 0;
  
  while (openDivs > 0 && index < htmlSnippet.length) {
    const nextOpen = htmlSnippet.indexOf('<div', index);
    const nextClose = htmlSnippet.indexOf('</div', index);
    
    if (nextClose === -1) {
      return htmlSnippet;
    }
    
    if (nextOpen !== -1 && nextOpen < nextClose) {
      openDivs++;
      index = nextOpen + 4;
    } else {
      openDivs--;
      index = nextClose + 6;
    }
  }
  
  return htmlSnippet.substring(0, index - 6).trim();
}

function cleanHtmlText(htmlStr) {
  const decodeHtml = (str) => {
    return str
      .replace(/&quot;/g, '"')
      .replace(/&amp;/g, '&')
      .replace(/&lt;/g, '<')
      .replace(/&gt;/g, '>')
      .replace(/&#39;/g, "'")
      .replace(/&nbsp;/g, ' ');
  };
  const stripped = htmlStr.replace(/<[^>]*>/g, '').replace(/\s+/g, ' ').trim();
  return decodeHtml(stripped);
}

// --- GEMINI AI INTEGRATION ---

function getGeminiApiKey() {
  let apiKey = process.env.GEMINI_API_KEY;
  if (!apiKey) {
    try {
      const keyPath = path.join(__dirname, '..', '.gemini_key');
      if (fs.existsSync(keyPath)) {
        apiKey = fs.readFileSync(keyPath, 'utf8').trim();
      }
    } catch (e) {
      console.warn("Could not read local .gemini_key file:", e);
    }
  }
  return apiKey;
}

async function translateArabicToIndonesian(apiKey, text) {
  const url = `https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key=${apiKey}`;
  const prompt = `Translate the following classical Arabic Hadith commentary (Syarah) into high-quality, contextually accurate Indonesian.

Strict rules for translation:
1. CONTEXTUAL OVER LITERAL: Do not use raw, word-for-word machine translation. Translate based on the contextual meaning of classical Arabic (Uslub Bahasa Arab Klasik/Turots).
2. ISLAMIC TERMINOLOGY STANDARD: Keep well-known Islamic/Hadith terms in their standard Indonesian absorbed form rather than translating them literally. For example:
   - "Fiqh" remains "Fikih" (not "pemahaman")
   - "Sunnah" remains "Sunnah" (not "jalan")
   - "Kafir/Syirik" remains "Kafir/Syirik" (not "orang yang ingkar/menyekutukan")
   - "Ta'wil" remains "Takwil"
   - "Dalil" remains "Dalil"
   - "Hadits", "Sanad", "Matan", "Ulama", "Tsiqah", "Shahih", "Tabi'in", "Sahabat" should remain in their standard Indonesian absorbed form.
3. COMPACT AND CLEAN: Remove repetitive rhetorical phrases common in Arabic commentary that sound unnatural in Indonesian, but NEVER alter or omit the core theological and legal conclusions.
4. RESPONSE FORMAT: Return only the translated Indonesian text. Do not wrap the response in JSON or Markdown block unless requested, just return the plain translation.

Arabic Syarah text:
${text}`;

  const response = await fetch(url, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      contents: [{ parts: [{ text: prompt }] }]
    })
  });

  if (!response.ok) {
    throw new Error(`Gemini API returned status ${response.status}`);
  }

  const data = await response.json();
  if (data.candidates && data.candidates[0] && data.candidates[0].content && data.candidates[0].content.parts[0]) {
    return data.candidates[0].content.parts[0].text.trim();
  } else {
    throw new Error('Unexpected Gemini response format: ' + JSON.stringify(data));
  }
}
