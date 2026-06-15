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
      // Try Dorar.net first, fallback to Gemini AI if blocked (Cloudflare 403)
      let dorarSuccess = false;
      try {
        const searchUrl = `https://dorar.net/dorar_api.json?skey=${encodeURIComponent(sharhQuery)}`;
        const response = await fetch(searchUrl, {
          headers: {
            ...dorarHeaders,
            "Accept": "application/json, text/plain, */*"
          },
          signal: AbortSignal.timeout(8000) // 8s timeout
        });
        
        if (response.ok) {
          const data = await response.json();
          if (data.ahadith && data.ahadith.result) {
            const parsedResults = parseDorarHtml(data.ahadith.result);
            const bestMatch = parsedResults.find(item => item.sharhId) || parsedResults[0];
            
            if (bestMatch && bestMatch.sharhId) {
              // Fetch the syarah explanation page
              const pageUrl = `https://dorar.net/hadith/sharh/${encodeURIComponent(bestMatch.sharhId)}`;
              const pageResponse = await fetch(pageUrl, { 
                headers: dorarHeaders,
                signal: AbortSignal.timeout(8000)
              });
              
              if (pageResponse.ok) {
                const pageHtml = await pageResponse.text();
                const rawSharhHtml = extractSharhText(pageHtml);
                
                if (rawSharhHtml) {
                  const cleanSharhAr = cleanHtmlText(rawSharhHtml);
                  dorarSuccess = true;
                  
                  // Attempt to translate via Gemini AI
                  const apiKey = getGeminiApiKey();
                  if (!apiKey) {
                    res.status(200).json({
                      sharh_ar: cleanSharhAr,
                      sharh_id: null,
                      source: 'dorar',
                      error: "Gemini API key is not configured."
                    });
                    return;
                  }
                  
                  try {
                    const translation = await translateArabicToIndonesian(apiKey, cleanSharhAr);
                    res.status(200).json({
                      sharh_ar: cleanSharhAr,
                      sharh_id: translation,
                      source: 'dorar'
                    });
                  } catch (transErr) {
                    res.status(200).json({
                      sharh_ar: cleanSharhAr,
                      sharh_id: null,
                      source: 'dorar',
                      error: `Gagal menerjemahkan: ${transErr.message}`
                    });
                  }
                  return;
                }
              }
            }
          }
        }
        // If we reach here, Dorar returned non-ok or no valid data — fall through to Gemini fallback
      } catch (dorarErr) {
        console.warn("Dorar.net unreachable, falling back to Gemini AI syarah:", dorarErr.message);
      }
      
      // Fallback: Generate syarah directly via Gemini AI
      if (!dorarSuccess) {
        const apiKey = getGeminiApiKey();
        if (!apiKey) {
          res.status(200).json({
            sharh_ar: null,
            sharh_id: null,
            error: "Dorar.net tidak dapat diakses dan Gemini API key tidak dikonfigurasi."
          });
          return;
        }
        
        try {
          const syarahResult = await generateSyarahWithGemini(apiKey, sharhQuery);
          res.status(200).json({
            sharh_ar: null,
            sharh_id: syarahResult,
            source: 'gemini-ai'
          });
        } catch (geminiErr) {
          res.status(200).json({
            sharh_ar: null,
            sharh_id: null,
            error: `Dorar.net diblokir Cloudflare dan Gemini gagal: ${geminiErr.message}`
          });
        }
        return;
      }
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
  const prompt = `Kamu adalah seorang penerjemah profesional yang ahli dalam Bahasa Arab Klasik (Turots) dan Studi Islam. Tugasmu adalah menerjemahkan teks Syarah Hadis (Komentar/Penjelasan Hadis) dari Bahasa Arab ke Bahasa Indonesia dengan standar mutu akademis tertinggi.

PROTOKOL TERJEMAHAN KETAT:

1. KONTEKSTUAL, BUKAN HARFIAH: Jangan terjemahkan kata per kata. Pahami konteks kalimat secara utuh dalam uslub Bahasa Arab Klasik, lalu ungkapkan maknanya dalam Bahasa Indonesia yang alami, runtut, dan mudah dipahami oleh pembaca umum Muslim Indonesia.

2. STANDAR TERMINOLOGI ISLAM: Pertahankan istilah-istilah Islam yang sudah lazim diserap ke dalam Bahasa Indonesia. JANGAN terjemahkan istilah berikut secara harfiah:
   - Fikih (bukan "pemahaman"), Sunnah (bukan "jalan"), Hadits, Sanad, Matan, Isnad
   - Dalil (bukan "bukti"), Hujjah, Ijma', Qiyas, Ijtihad, Istinbath
   - Takwil, Tafsir, Nasikh-Mansukh, Asbabul Wurud
   - Sahih, Hasan, Dhaif, Maudhu', Mutawatir, Ahad, Gharib, Marfu', Mauquf, Maqthu'
   - Tsiqah, Shaduq, Dhabit, Tadlis, Jarh wa Ta'dil
   - Sahabat, Tabi'in, Tabi'ut Tabi'in, Muhaddits, Hafizh, Imam
   - Kafir, Syirik, Munafik, Fasik, Bid'ah, Khurafat
   - Wajib, Sunnah, Mubah, Makruh, Haram, Mandub, Mustahab
   - Wudhu, Tayammum, Janabah, Thaharah, Najis, Istinja
   - Salat, Zakat, Puasa/Shaum, Haji, Umrah, Jihad, Dakwah
   - Ruku', Sujud, I'tidal, Tasyahhud, Qunut, Witir, Tahajud
   - Khutbah, Jum'at, Jamaah, Makmum, Imam (dalam konteks salat)
   - Akad, Nikah, Talak, Iddah, Mahar, Nafkah, Wali, Khulu'
   - Riba, Gharar, Jual-Beli, Wakaf, Wasiat, Faraidh/Waris
   - Taubat, Istighfar, Dzikir, Doa, Tawakal, Syukur, Sabar
   - Syariat, Aqidah, Akhlak, Muamalah, Ibadah, Ubudiyyah

3. FORMAT OUTPUT:
   - Pisahkan menjadi paragraf-paragraf logis yang rapi (satu paragraf per poin/topik pembahasan)
   - Jangan gunakan bullet points, numbering, atau format Markdown
   - Jaga keutuhan alur argumentasi dari teks asli

4. RINGKAS DAN BERSIH: Hilangkan frasa retoris berulang yang lazim dalam penulisan Arab klasik (seperti pengulangan "فقال" "وقد قال" berulang kali) yang terdengar tidak alami dalam Bahasa Indonesia, tetapi JANGAN PERNAH mengubah atau menghilangkan kesimpulan teologis dan hukum inti (fiqhiyyah).

5. PENTING: Kembalikan HANYA teks terjemahan Bahasa Indonesia murni. Jangan bungkus dalam JSON, Markdown, atau format apapun. Jangan tambahkan komentar atau catatan penerjemah.

TEKS SYARAH ARAB YANG HARUS DITERJEMAHKAN:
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

// --- GEMINI AI SYARAH GENERATION (Fallback when Dorar.net is blocked) ---

async function generateSyarahWithGemini(apiKey, arabicHadithText) {
  const url = `https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key=${apiKey}`;
  const prompt = `Kamu adalah seorang ulama hadis (Muhaddits) dan pakar Studi Islam yang ahli. Tugasmu adalah menulis Syarah (Penjelasan/Komentar) untuk potongan teks hadis berikut dalam Bahasa Indonesia yang berkualitas tinggi.

INSTRUKSI:
1. Tulis penjelasan syarah yang komprehensif namun ringkas untuk hadis ini.
2. Bahas konteks hadis (Asbabul Wurud jika diketahui), makna inti, faidah/hikmah, dan hukum fikih yang terkandung.
3. Sebutkan pendapat ulama yang relevan jika ada (misalnya Imam Nawawi, Ibnu Hajar, Ibnu Qayyim, dll.).
4. Gunakan istilah Islam standar Indonesia (Fikih, Sunnah, Hadits, Sanad, Dalil, Sahih, Hasan, Dhaif, dll.) — JANGAN terjemahkan istilah ini secara harfiah.
5. Pisahkan menjadi paragraf-paragraf logis yang rapi.
6. Kembalikan HANYA teks syarah Bahasa Indonesia murni tanpa format Markdown, JSON, atau bullet points.

TEKS HADIS:
${arabicHadithText}`;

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

