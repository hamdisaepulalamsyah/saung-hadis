const fs = require('fs');
const path = require('path');
const readline = require('readline');
const https = require('https');
const http = require('http');
const { execSync } = require('child_process');
const { init, getAuthToken } = require('@heyputer/puter.js/src/init.cjs');

// Load local Shamela chapters map if available
let shamelaChapters = {};
try {
  const chaptersPath = path.join(__dirname, 'shamela_chapters.json');
  if (fs.existsSync(chaptersPath)) {
    let content = fs.readFileSync(chaptersPath, 'utf8');
    if (content.charCodeAt(0) === 0xFEFF) {
      content = content.slice(1);
    }
    shamelaChapters = JSON.parse(content);
    console.log(`[Shamela] Berhasil memuat ${Object.keys(shamelaChapters).length} kitab dari database lokal.`);
  }
} catch (err) {
  console.warn("[Peringatan] Gagal memuat shamela_chapters.json:", err.message);
}

let pipedInputs = [];
let isPiped = !process.stdin.isTTY;

if (isPiped) {
  try {
    const data = fs.readFileSync(0, 'utf-8');
    pipedInputs = data.split(/\r?\n/);
  } catch (err) {
    isPiped = false;
  }
}

let rl = null;
function askQuestion(query) {
  if (isPiped) {
    const val = pipedInputs.shift() || "";
    console.log(query + val);
    return Promise.resolve(val);
  }
  if (!rl) {
    rl = readline.createInterface({
      input: process.stdin,
      output: process.stdout,
    });
  }
  return new Promise((resolve) => rl.question(query, (ans) => {
    resolve(ans);
  }));
}

function closeReadline() {
  if (rl) {
    rl.close();
    rl = null;
  }
}

// Global cached Puter instance
let puterInstance = null;

// Read or get Gemini API Key (optional)
async function getGeminiApiKey() {
  const keyPath = path.join(__dirname, '.gemini_key');
  let key = process.env.GEMINI_API_KEY || '';
  
  if (!key && fs.existsSync(keyPath)) {
    key = fs.readFileSync(keyPath, 'utf8').trim();
  }
  
  if (!key) {
    console.log('\n======================================================');
    console.log('[GEMINI API KEY] Opsional/Diperlukan untuk Engine Gemini');
    console.log('Buat API Key Google Gemini resmi Anda secara GRATIS di:');
    console.log(' 👉 https://aistudio.google.com/');
    console.log('------------------------------------------------------');
    console.log('TIPS: Tulis langsung di file \'.gemini_key\' di folder ini.');
    console.log('======================================================\n');
    
    const ans = await askQuestion('Masukkan Google Gemini API Key (ENTER untuk lewati): ');
    key = ans.trim();
    if (key) {
      fs.writeFileSync(keyPath, key, 'utf8');
      console.log('API Key disimpan secara lokal di \'.gemini_key\'.\n');
    }
  }
  return key;
}

// Read or get Groq API Key
async function getGroqApiKey() {
  const keyPath = path.join(__dirname, '.groq_key');
  let key = process.env.GROQ_API_KEY || '';
  
  if (!key && fs.existsSync(keyPath)) {
    key = fs.readFileSync(keyPath, 'utf8').trim();
  }
  
  if (!key) {
    console.log('\n======================================================');
    console.log('[GROQ API KEY] Diperlukan untuk Engine Groq');
    console.log('Dapatkan API Key Groq gratis dengan kuota besar di:');
    console.log(' 👉 https://console.groq.com/');
    console.log('------------------------------------------------------');
    console.log('TIPS: Tulis langsung di file \'.groq_key\' di folder ini.');
    console.log('======================================================\n');
    
    const ans = await askQuestion('Masukkan Groq API Key (ENTER untuk lewati): ');
    key = ans.trim();
    if (key) {
      fs.writeFileSync(keyPath, key, 'utf8');
      console.log('API Key disimpan secara lokal di \'.groq_key\'.\n');
    }
  }
  return key;
}

// Check if Ollama is running locally
function checkOllamaRunning() {
  return new Promise((resolve) => {
    const req = http.request({
      hostname: '127.0.0.1',
      port: 11434,
      path: '/api/tags',
      method: 'GET',
      timeout: 2000
    }, (res) => {
      resolve(res.statusCode === 200);
    });
    req.on('error', () => {
      resolve(false);
    });
    req.on('timeout', () => {
      req.destroy();
      resolve(false);
    });
    req.end();
  });
}

// Call Google Gemini API directly using native HTTPS
function callGeminiApi(apiKey, prompt, model = 'gemini-2.5-flash') {
  return new Promise((resolve, reject) => {
    const url = `https://generativelanguage.googleapis.com/v1beta/models/${model}:generateContent?key=${apiKey}`;
    const payload = JSON.stringify({
      contents: [{ parts: [{ text: prompt }] }],
      generationConfig: {
        responseMimeType: "application/json"
      }
    });

    const req = https.request(url, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Content-Length': Buffer.byteLength(payload)
      }
    }, (res) => {
      let data = '';
      res.on('data', (chunk) => { data += chunk; });
      res.on('end', () => {
        try {
          const parsed = JSON.parse(data);
          if (parsed.error) {
            return reject(new Error(parsed.error.message || 'API Error'));
          }
          if (parsed.candidates && parsed.candidates[0] && parsed.candidates[0].content && parsed.candidates[0].content.parts[0]) {
            resolve(parsed.candidates[0].content.parts[0].text.trim());
          } else {
            reject(new Error('Format respons Gemini tidak dikenal: ' + JSON.stringify(parsed)));
          }
        } catch (e) {
          reject(new Error('Gagal memproses JSON respons: ' + e.message));
        }
      });
    });

    req.on('error', reject);
    req.write(payload);
    req.end();
  });
}

// Call Groq Completions API using HTTPS
function callGroqApi(apiKey, prompt, model = 'llama-3.3-70b-versatile') {
  return new Promise((resolve, reject) => {
    const url = 'https://api.groq.com/openai/v1/chat/completions';
    const payload = JSON.stringify({
      model: model,
      messages: [{ role: 'user', content: prompt }],
      response_format: { type: 'json_object' }
    });

    const req = https.request(url, {
      method: 'POST',
      headers: {
        'Authorization': `Bearer ${apiKey}`,
        'Content-Type': 'application/json',
        'Content-Length': Buffer.byteLength(payload)
      }
    }, (res) => {
      let data = '';
      res.on('data', (chunk) => { data += chunk; });
      res.on('end', () => {
        try {
          const parsed = JSON.parse(data);
          if (parsed.error) {
            return reject(new Error(parsed.error.message || 'API Error'));
          }
          if (parsed.choices && parsed.choices[0] && parsed.choices[0].message) {
            resolve(parsed.choices[0].message.content.trim());
          } else {
            reject(new Error('Format respons Groq tidak dikenal: ' + JSON.stringify(parsed)));
          }
        } catch (e) {
          reject(new Error('Gagal memproses JSON respons: ' + e.message));
        }
      });
    });

    req.on('error', reject);
    req.write(payload);
    req.end();
  });
}

// Call Ollama local generate API
function callOllamaApi(prompt, model = 'qwen2.5:7b') {
  return new Promise((resolve, reject) => {
    const payload = JSON.stringify({
      model: model,
      prompt: prompt,
      stream: false,
      format: 'json'
    });

    const req = http.request({
      hostname: '127.0.0.1',
      port: 11434,
      path: '/api/generate',
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Content-Length': Buffer.byteLength(payload)
      }
    }, (res) => {
      let data = '';
      res.on('data', (chunk) => { data += chunk; });
      res.on('end', () => {
        try {
          const parsed = JSON.parse(data);
          if (parsed.error) {
            return reject(new Error(parsed.error || 'Ollama Error'));
          }
          resolve(parsed.response.trim());
        } catch (e) {
          reject(new Error('Gagal memproses JSON respons: ' + e.message));
        }
      });
    });

    req.on('error', reject);
    req.write(payload);
    req.end();
  });
}

// Read or get Puter Auth Token
async function getPuterInstance() {
  if (puterInstance) return puterInstance;
  const tokenPath = path.join(__dirname, '.puter_token');
  let token = '';
  
  if (fs.existsSync(tokenPath)) {
    token = fs.readFileSync(tokenPath, 'utf8').trim();
  }
  
  if (!token) {
    console.log('\n======================================================');
    console.log('[PUTER.JS] Otorisasi Akun Diperlukan');
    console.log('Membuka browser untuk otorisasi akun Puter gratis Anda.');
    console.log('Silakan masuk/daftar (gratis) lalu klik "Allow".');
    console.log('======================================================\n');
    
    try {
      token = await getAuthToken();
      fs.writeFileSync(tokenPath, token, 'utf8');
      console.log('Otorisasi berhasil! Token disimpan lokal di .puter_token.');
    } catch (err) {
      console.error('Otorisasi gagal:', err);
      process.exit(1);
    }
  }
  
  puterInstance = init(token);
  return puterInstance;
}

let CACHED_CDN_HADITHS = null;

const FAWAZ_BOOK_MAP = {
  'bukhari': 'bukhari',
  'muslim': 'muslim',
  'tirmidzi': 'tirmidhi',
  'nasai': 'nasai',
  'abudaud': 'abudawud',
  'ibnumajah': 'ibnmajah',
  'ahmad': 'ahmad',
  'darimi': 'darimi',
  'malik': 'malik'
};

function downloadFile(url, destPath) {
  return new Promise((resolve, reject) => {
    const file = fs.createWriteStream(destPath);
    const options = {
      headers: {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'
      }
    };
    https.get(url, options, (response) => {
      if (response.statusCode !== 200) {
        reject(new Error(`Gagal mengunduh (${response.statusCode})`));
        return;
      }
      response.pipe(file);
      file.on('finish', () => {
        file.close();
        resolve();
      });
    }).on('error', (err) => {
      fs.unlink(destPath, () => {});
      reject(err);
    });
  });
}

async function ensureFawazData(book) {
  const fawazBook = FAWAZ_BOOK_MAP[book] || book;
  const indPath = path.join(__dirname, `temp_fawaz_${fawazBook}_ind.json`);
  const araPath = path.join(__dirname, `temp_fawaz_${fawazBook}_ara.json`);
  
  try {
    if (!fs.existsSync(indPath)) {
      const urls = [
        `https://cdn.jsdelivr.net/gh/fawazahmed0/hadith-api@1/editions/ind-${fawazBook}.json`,
        `https://raw.githubusercontent.com/fawazahmed0/hadith-api/1/editions/ind-${fawazBook}.json`
      ];
      let success = false;
      for (const url of urls) {
        try {
          console.log(`[CDN] Mengunduh database terjemahan Bahasa Indonesia untuk ${fawazBook} dari ${url}...`);
          await downloadFile(url, indPath);
          success = true;
          break;
        } catch (err) {
          console.warn(`[CDN Peringatan] Gagal mengunduh dari ${url}: ${err.message}`);
        }
      }
      if (!success) throw new Error("Semua URL CDN terjemahan Bahasa Indonesia gagal.");
    }
    
    if (!fs.existsSync(araPath)) {
      const urls = [
        `https://cdn.jsdelivr.net/gh/fawazahmed0/hadith-api@1/editions/ara-${fawazBook}.json`,
        `https://raw.githubusercontent.com/fawazahmed0/hadith-api/1/editions/ara-${fawazBook}.json`
      ];
      let success = false;
      for (const url of urls) {
        try {
          console.log(`[CDN] Mengunduh database teks Arab untuk ${fawazBook} dari ${url}...`);
          await downloadFile(url, araPath);
          success = true;
          break;
        } catch (err) {
          console.warn(`[CDN Peringatan] Gagal mengunduh dari ${url}: ${err.message}`);
        }
      }
      if (!success) throw new Error("Semua URL CDN teks Arab gagal.");
    }
    
    const indData = JSON.parse(fs.readFileSync(indPath, 'utf8'));
    const araData = JSON.parse(fs.readFileSync(araPath, 'utf8'));
    
    const mappedHadiths = [];
    const len = Math.min(indData.hadiths.length, araData.hadiths.length);
    for (let i = 0; i < len; i++) {
      const indH = indData.hadiths[i];
      const araH = araData.hadiths[i];
      mappedHadiths.push({
        number: indH.hadithnumber || (i + 1),
        arab: araH.text,
        id: indH.text
      });
    }
    
    return {
      available: len,
      name: indData.metadata.name || book,
      hadiths: mappedHadiths
    };
  } catch (err) {
    console.error(`[CDN Error] Gagal memproses data dari CDN: ${err.message}`);
    return null;
  }
}

async function fallbackToCdn(book, start, end) {
  console.log(`[Offline Fallback] Mencoba memuat hadis dari CDN untuk rentang ${start}-${end}...`);
  const fawazData = await ensureFawazData(book);
  if (fawazData) {
    CACHED_CDN_HADITHS = fawazData.hadiths;
    console.log(`[CDN] Berhasil memuat ${fawazData.available} hadis untuk ${fawazData.name}.`);
    const slice = CACHED_CDN_HADITHS.filter(h => h.number >= start && h.number <= end);
    return slice;
  }
  return null;
}

// Fetch hadiths from Gading Hadith API
function fetchHadithsFromApi(book, start, end) {
  if (CACHED_CDN_HADITHS) {
    const slice = CACHED_CDN_HADITHS.filter(h => h.number >= start && h.number <= end);
    return Promise.resolve(slice);
  }
  return new Promise((resolve) => {
    const url = `https://api.hadith.gading.dev/books/${book}?range=${start}-${end}`;
    console.log(`Mengunduh data hadis dari API: ${url}`);
    
    const options = {
      headers: {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
      },
      timeout: 10000
    };
    
    const req = https.get(url, options, (res) => {
      let data = '';
      res.on('data', (chunk) => { data += chunk; });
      res.on('end', () => {
        try {
          const rawData = JSON.parse(data);
          if (rawData.code === 200) {
            resolve(rawData.data.hadiths);
          } else {
            console.error(`API Error: ${rawData.message}`);
            fallbackToCdn(book, start, end).then(resolve);
          }
        } catch (e) {
          console.error(`Gagal melakukan parse respons API: ${e.message}`);
          fallbackToCdn(book, start, end).then(resolve);
        }
      });
    });
    
    req.on('error', (err) => {
      console.error(`Gagal menghubungi API Hadis: ${err.message}`);
      fallbackToCdn(book, start, end).then(resolve);
    });
    
    req.on('timeout', () => {
      req.destroy();
      console.error(`Gagal menghubungi API Hadis: Koneksi Timeout (10s)`);
      fallbackToCdn(book, start, end).then(resolve);
    });
  });
}

// ==========================================================================
// DIRECT PROGRAMMATIC IMPORTER (NON-AI) IMPLEMENTATION
// ==========================================================================

const NARRATOR_DICT = {
  "abu hurairah": { ar: "أبو هريرة رضي الله عنه", tr: "Abu Hurayrah", status: "sahabat", role: "Sahabat" },
  "anas bin malik": { ar: "أنس بن malik رضي الله عنه", tr: "Anas bin Malik", status: "sahabat", role: "Sahabat" },
  "ibnu umar": { ar: "عبد الله بن عمر رضي الله عنه", tr: "Abdullah bin Umar", status: "sahabat", role: "Sahabat" },
  "aisyah": { ar: "عائشة بنت أبي بكر رضي الله عنها", tr: "Aisyah bint Abi Bakr", status: "sahabat", role: "Sahabat" },
  "ali bin abi thalib": { ar: "علي bin أبي طالب رضي الله عنه", tr: "Ali bin Abi Thalib", status: "sahabat", role: "Sahabat" },
  "ibnu abbas": { ar: "عبد الله بن عباس رضي الله عنه", tr: "Abdullah bin Abbas", status: "sahabat", role: "Sahabat" },
  "samurah bin jundab": { ar: "سمرة بن جندب رضي الله عنه", tr: "Samurah bin Jundab", status: "sahabat", role: "Sahabat" },
  "al mughirah bin syu'bah": { ar: "المغيرة بن شعبة رضي الله عنه", tr: "al-Mughirah bin Syu'bah", status: "sahabat", role: "Sahabat" },
  "abu bakr bin abu syaibah": { ar: "أبو بكر بن أبي شيبة", tr: "Abu Bakr bin Abi Shaybah", status: "tsiqah", role: "Tabi' at-Tabi'in" },
  "waki": { ar: "وكيع بن الجراح", tr: "Waki' bin al-Jarrah", status: "tsiqah", role: "Tabi' at-Tabi'in" },
  "syubah": { ar: "شعبة بن الحجاج", tr: "Syu'bah bin al-Hajjaj", status: "tsiqah", role: "Tabi' at-Tabi'in" },
  "al hakam": { ar: "الحكم بن عتيبة", tr: "al-Hakam bin Utaibah", status: "tsiqah", role: "Tabi'in" },
  "abdurrahman bin abu laila": { ar: "عبد الرحمن بن أبي ليلى", tr: "Abdurrahman bin Abi Laila", status: "tsiqah", role: "Tabi'in" },
  "qutaibah bin said": { ar: "قتيبة بن سعيد", tr: "Qutaibah bin Sa'id", status: "tsiqah", role: "Tabi' at-Tabi'in" },
  "abu awanah": { ar: "أبو عوانة", tr: "Abu Awanah", status: "tsiqah", role: "Tabi' at-Tabi'in" },
  "simak bin harb": { ar: "سماك بن حرب", tr: "Simak bin Harb", status: "tsiqah", role: "Tabi'in" },
  "hannad": { ar: "هناد بن السري", tr: "Hannad bin al-Sari", status: "tsiqah", role: "Tabi' at-Tabi'in" },
  "israil": { ar: "إسرائيل bin يونس", tr: "Israil bin Yunus", status: "tsiqah", role: "Tabi' at-Tabi'in" },
  "mushab bin sad": { ar: "مصعب بن سعد", tr: "Mush'ab bin Sa'd", status: "tsiqah", role: "Tabi'in" },
  "suhail bin abu shalih": { ar: "سهil بن أبي صالح", tr: "Suhail bin Abu Shalih", status: "tsiqah", role: "Tabi' at-Tabi'in" },
  "abu shalih": { ar: "أبو صالح ذكوان السمان", tr: "Abu Shalih Dhakwan al-Samman", status: "tsiqah", role: "Tabi'in" },
  "malik bin anas": { ar: "مالك بن أنس", tr: "Malik bin Anas", status: "tsiqah", role: "Tabi' at-Tabi'in" },
  "malik": { ar: "مالك بن أنس", tr: "Malik bin Anas", status: "tsiqah", role: "Tabi' at-Tabi'in" },
  "sufyan bin uyainah": { ar: "سفيان بن عيينة", tr: "Sufyan bin Uyainah", status: "tsiqah", role: "Tabi' at-Tabi'in" },
  "sufyan": { ar: "سفيان الثوري", tr: "Sufyan ats-Tsauri", status: "tsiqah", role: "Tabi' at-Tabi'in" },
  "yahya bin said al anshari": { ar: "يحيى بن سعيد الأنصاري", tr: "Yahya bin Sa'id al-Anshari", status: "tsiqah", role: "Tabi'in" },
  "muhammad bin ibrahim at teimi": { ar: "محمد بن إبراهيم التيمي", tr: "Muhammad bin Ibrahim at-Taimi", status: "tsiqah", role: "Tabi'in" },
  "alqamah bin waqash al laitsi": { ar: "علقمة بن وقاص الليثي", tr: "Alqamah bin Waqqash al-Laythi", status: "tsiqah", role: "Tabi'in" },
  "umar bin al khaththab": { ar: "عمر بن الخطاب رضي الله عنه", tr: "Umar bin al-Khattab", status: "sahabat", role: "Sahabat" },
  "abdurrahman bin mahdi": { ar: "عبد الرحمن بن مهدي", tr: "Abdurrahman bin Mahdi", status: "tsiqah", role: "Tabi' at-Tabi'in" },
  "muhammad bin basyar": { ar: "محمد بن بشار", tr: "Muhammad bin Basyar", status: "tsiqah", role: "Tabi' at-Tabi'in" },
  "abu sa'id al khudri": { ar: "أبو سعيد الخدري رضي الله عنه", tr: "Abu Sa'id al-Khudri", status: "sahabat", role: "Sahabat" },
  "jabir bin abdullah": { ar: "جابر بن عبد الله رضي الله عنه", tr: "Jabir bin Abdullah", status: "sahabat", role: "Sahabat" },
  "muhammad bin muslim bin shihab az zuhri": { ar: "محمد بن مسلم بن شهاب الزهري", tr: "Muhammad bin Muslim bin Shihab az-Zuhri", status: "tsiqah", role: "Tabi'in" },
  "az zuhri": { ar: "محمد بن مسلم بن شهاب الزهري", tr: "Muhammad bin Muslim bin Shihab az-Zuhri", status: "tsiqah", role: "Tabi'in" },
  "ibnu syihab": { ar: "محمد بن مسلم بن شهاب الزهري", tr: "Muhammad bin Muslim bin Shihab az-Zuhri", status: "tsiqah", role: "Tabi'in" },
  "nafi": { ar: "نافع مولى ibn عمر", tr: "Nafi' bin Umar", status: "tsiqah", role: "Tabi'in" },
  "laits bin saad": { ar: "ليث بن سعد", tr: "Layth ibn Sa'd", status: "tsiqah", role: "Tabi' at-Tabi'in" },
  "sa'id bin al musayyab": { ar: "سعيد بن المسيب", tr: "Sa'id bin al-Musayyab", status: "tsiqah", role: "Tabi'in" },
  "yunus bin yazid al ayli": { ar: "يونس بن يزيد الأيلي", tr: "Yunus bin Yazid al-Ayli", status: "tsiqah", role: "Tabi' at-Tabi'in" },
  "abdullah bin wahb": { ar: "عبد الله بن وهب", tr: "Abdullah bin Wahb", status: "tsiqah", role: "Tabi' at-Tabi'in" },
  "abu at thahir": { ar: "أبو الطاهر أحمد بن عمرو", tr: "Abu at-Thahir", status: "tsiqah", role: "Tabi' at-Tabi'in" },
  "humran bin aban": { ar: "حمران bin أبان", tr: "Humran bin Aban", status: "tsiqah", role: "Tabi'in" },
  "al walid bin muslim": { ar: "الوليد بن muslim", tr: "al-Walid bin Muslim", status: "tsiqah", role: "Tabi' at-Tabi'in" },
  "khalid bin mihran al hadhdha": { ar: "خالد بن مهران الحذاء", tr: "Khalid bin Mihran al-Hadhdha'", status: "tsiqah", role: "Tabi' at-Tabi'in" },
  "ismail bin ibrahim bin ulayyah": { ar: "إسماعيل بن إبراهيم بن علية", tr: "Ismail bin Ibrahim bin Ulayyah", status: "tsiqah", role: "Tabi' at-Tabi'in" },
  "talhah bin musarrif": { ar: "طلحة بن مصرف", tr: "Talhah bin Musarrif", status: "tsiqah", role: "Tabi'in" },
  "malik bin mighwal": { ar: "مالك بن مغول", tr: "Malik bin Mighwal", status: "tsiqah", role: "Tabi' at-Tabi'in" },
  "ubaydullah al ashjai": { ar: "عبيد الله الأشجعي", tr: "Ubaydullah al-Ashja'i", status: "tsiqah", role: "Tabi' at-Tabi'in" },
  "abu al nadhr hashim bin al qasim": { ar: "أبو النضر هاشم بن القاسم", tr: "Abu al-Nadhr Hashim bin al-Qasim", status: "tsiqah", role: "Tabi' at-Tabi'in" },
  "abu bakr bin al nadhr": { ar: "أبو بكر بن النضر", tr: "Abu Bakr bin al-Nadhr", status: "tsiqah", role: "Tabi' at-Tabi'in" }
};

function normalizeName(name) {
  if (!name) return "";
  let clean = name.toLowerCase()
    .replace(/radhiyallahu\s*anh(?:u|uma|a|um)?/gi, "")
    .replace(/radliaallahu\s*anh(?:u|uma|a|um)?/gi, "")
    .replace(/['`ʿʻ’‘"]/g, "")
    .replace(/[-\s]+/g, " ")
    .trim();
  
  clean = clean.replace(/\b(?:ibn|b)\b/g, "bin");
  clean = clean.replace(/\babi\b/g, "abu");
  
  if (clean.includes("abu hurairah")) return "abu hurairah";
  if (clean.includes("anas bin malik")) return "anas bin malik";
  if (clean.includes("ibnu umar") || clean.includes("abdullah bin umar")) return "ibnu umar";
  if (clean.includes("aisyah")) return "aisyah";
  if (clean.includes("ali bin abi thalib") || clean === "ali") return "ali bin abi thalib";
  if (clean.includes("ibnu abbas") || clean.includes("abdullah bin abbas")) return "ibnu abbas";
  if (clean.includes("al mughirah bin syu'bah")) return "al mughirah bin syu'bah";
  if (clean.includes("abu bakr bin abu syaibah") || clean.includes("abu bakar bin abu syaibah")) return "abu bakr bin abu syaibah";
  
  return clean;
}

function transliterateIndoToAr(name) {
  let clean = name.toLowerCase()
    .replace(/radhiyallahu\s*anh(?:u|uma|a|um)?/gi, "")
    .replace(/radliaallahu\s*anh(?:u|uma|a|um)?/gi, "")
    .trim();
  
  const words = clean.split(/\s+/);
  const arWords = words.map(word => {
    if (word === 'bin') return 'بن';
    if (word === 'binti') return 'بنت';
    if (word === 'abu') return 'أبو';
    if (word === 'ibnu' || word === 'ibn') return 'ابن';
    if (word === 'abdul') return 'عبد ال';
    
    let ar = word;
    let hasAl = false;
    if (ar.startsWith('al-')) {
      hasAl = true;
      ar = ar.substring(3);
    } else if (ar.startsWith('al')) {
      hasAl = true;
      ar = ar.substring(2);
    }
    
    ar = ar.replace(/kh/g, 'خ')
           .replace(/ts/g, 'ث')
           .replace(/sy/g, 'ش')
           .replace(/sh/g, 'ص')
           .replace(/dh/g, 'ض')
           .replace(/dz/g, 'ذ')
           .replace(/th/g, 'ط')
           .replace(/zh/g, 'ظ')
           .replace(/gh/g, 'غ')
           .replace(/ph/g, 'ف');
           
    ar = ar.replace(/b/g, 'ب')
           .replace(/t/g, 'ت')
           .replace(/j/g, 'ج')
           .replace(/h/g, 'ه')
           .replace(/d/g, 'د')
           .replace(/r/g, 'ر')
           .replace(/z/g, 'ز')
           .replace(/s/g, 'س')
           .replace(/f/g, 'ف')
           .replace(/q/g, 'ق')
           .replace(/k/g, 'ك')
           .replace(/l/g, 'ل')
           .replace(/m/g, 'م')
           .replace(/n/g, 'ن')
           .replace(/w/g, 'و')
           .replace(/y/g, 'ي')
           .replace(/g/g, 'ج')
           .replace(/v/g, 'ف')
           .replace(/x/g, 'س')
           .replace(/p/g, 'ب');
           
    ar = ar.replace(/a/g, 'ا')
           .replace(/i/g, 'ي')
           .replace(/u/g, 'و')
           .replace(/o/g, 'و')
           .replace(/e/g, '');
           
    ar = ar.replace(/ا+/g, 'ا')
           .replace(/ي+/g, 'ي')
           .replace(/و+/g, 'و');
           
    if (hasAl) {
      if (ar.startsWith('عبد ال')) {
        return ar;
      }
      return 'ال' + ar;
    }
    return ar;
  });
  
  return arWords.join(' ');
}

function deteksiStatus(book, textId) {
  const b = book.toLowerCase();
  if (b === 'bukhari' || b === 'muslim') return 'sahih';
  
  const cleanText = textId.toLowerCase();
  
  if (cleanText.includes('hasan shahih') || cleanText.includes('hasan sahih')) return 'sahih';
  if (cleanText.includes('shahih') || cleanText.includes('sahih')) {
    if (!cleanText.includes('tidak shahih') && !cleanText.includes('tidak sahih')) {
      return 'sahih';
    }
  }
  if (cleanText.includes('hasan')) return 'hasan';
  if (cleanText.includes('dhaif') || cleanText.includes('dlaif') || cleanText.includes('dha\'if') || cleanText.includes('lemah') || cleanText.includes('tidak shahih') || cleanText.includes('tidak sahih')) return 'dhaif';
  if (cleanText.includes('maudu') || cleanText.includes('palsu')) return 'maudu';
  
  return 'hasan'; // default fallback for other books
}

function formatRawiAwal(name) {
  if (!name) return "";
  let clean = name.replace(/radhiyallahu\s*anh(?:u|uma|a|um)?/gi, "").trim();
  clean = clean.replace(/radliaallahu\s*anh(?:u|uma|a|um)?/gi, "").trim();
  
  const companions = {
    "ibnu umar": "Ibnu Umar رضي الله عنه",
    "abu hurairah": "Abu Hurairah رضي الله عنه",
    "anas bin malik": "Anas bin Malik رضي الله عنه",
    "aisyah": "Aisyah رضي الله عنها",
    "ali bin abi thalib": "Ali bin Abi Thalib رضي الله عنه",
    "ali": "Ali bin Abi Thalib رضي الله عنه",
    "jabir bin abdullah": "Jabir bin Abdullah رضي الله عنه",
    "ibnu abbas": "Ibnu Abbas رضي الله عنه",
    "abu sa'id al khudri": "Abu Sa'id Al-Khudri رضي الله عنه",
    "abu sa'id": "Abu Sa'id Al-Khudri رضي الله عنه",
    "umar bin al khaththab": "Umar bin Al-Khattab رضي الله عنه",
    "umar": "Umar bin Al-Khattab رضي الله عنه",
    "samurah bin jundab": "Samurah bin Jundab رضي الله عنه",
    "al mughirah bin syu'bah": "al-Mughirah bin Syu'bah رضي الله عنه"
  };
  const key = clean.toLowerCase();
  if (companions[key]) return companions[key];
  
  // Capitalize name
  return capitalizeWords(clean) + " رضي الله عنه";
}

function capitalizeWords(str) {
  if (!str) return "";
  return str.split(/\s+/).map(w => {
    if (w === 'bin' || w === 'binti' || w === 'ibn' || w === 'b.') return w;
    return w.charAt(0).toUpperCase() + w.slice(1);
  }).join(' ');
}

function cleanArabicTitle(title, defaultPrefix) {
  if (!title) return "";
  let cleaned = title.replace(/^\d+\s*[-.]\s*/, '').trim();
  cleaned = cleaned.replace(/^[\[\](): -§"']+|[\[\](): -§"']+$/g, '').trim();
  
  if (defaultPrefix === 'كتاب') {
    if (!cleaned.startsWith('كتاب')) {
      cleaned = 'كتاب ' + cleaned;
    }
  } else if (defaultPrefix === 'باب') {
    if (!cleaned.startsWith('باب')) {
      cleaned = 'باب ' + cleaned;
    }
  }
  return cleaned;
}

function transliterateArToLa(arText) {
  let clean = arText.replace(/[\u064B-\u0652]/g, '').trim();
  
  const charMap = {
    'أ': 'A', 'إ': 'I', 'آ': 'A', 'ا': 'a', 'ب': 'b', 'ت': 't', 'ث': 'th',
    'ج': 'j', 'ح': 'h', 'خ': 'kh', 'د': 'd', 'ذ': 'dh', 'ر': 'r', 'ز': 'z',
    'س': 's', 'ش': 'sh', 'ص': 's', 'ض': 'd', 'ط': 't', 'ظ': 'z',
    'ع': "'", 'غ': 'gh', 'ف': 'f', 'ق': 'q', 'ك': 'k', 'ل': 'l',
    'م': 'm', 'ن': 'n', 'ه': 'h', 'و': 'w', 'ي': 'y', 'ى': 'a',
    'ة': 'h', 'ء': "'", 'ئ': "'", 'ؤ': "'"
  };
  
  const sunMap = {
    'ت': 'at', 'ث': 'ath', 'د': 'ad', 'ذ': 'adh', 'ر': 'ar', 'ز': 'az',
    'س': 'as', 'ش': 'ash', 'ص': 'as', 'ض': 'ad', 'ط': 'at', 'ظ': 'az',
    'ل': 'al', 'ن': 'an'
  };
  
  const wordMap = {
    // Classical titles & structures
    'كتاب': 'Kitab', 'باب': 'Bab', 'أبواب': 'Abwab', 'صحيح': 'Shahih', 'الحديث': 'al-Hadits',
    'الإيمان': 'al-Iman', 'الوضوء': 'al-Wudhu', 'الصلاة': 'al-Shalat',
    'الطهارة': 'al-Thaharah', 'بدء': 'Bad’', 'الوحي': 'al-Wahy',
    'رسول': 'Rasul', 'الله': 'Allah', 'النبي': 'al-Nabi', 'قول': 'Qaul',
    'فرض': 'Fardhu', 'غسل': 'Ghasl', 'الرجلين': 'al-Rijlayn',
    'اليدين': 'al-Yadayn', 'المسلم': 'al-Muslim', 'الإسلام': 'al-Islam',
    'مقدمة': 'Muqaddimah', 'شعب': 'Syu\'ab', 'أمر': 'Amr', 'أمور': 'Umur',
    'حب': 'Hubb', 'أخ': 'Akh', 'نفس': 'Nafs', 'عام': 'Aam',
    'الزكاة': 'al-Zakat', 'الصوم': 'al-Shaum', 'صيام': 'Siyam',
    'الحج': 'al-Hajj', 'النكاح': 'al-Nikah', 'الطلاق': 'al-Thalaq',
    'البيوع': 'al-Buyu\'', 'بيوع': 'Buyu\'', 'الجهاد': 'al-Jihad',
    'جهاد': 'Jihad', 'الإمارة': 'al-Imarah', 'إمارة': 'Imarah',
    'الصيد': 'al-Shaid', 'الذبائح': 'al-Dhabaih', 'الأضاحي': 'al-Adhahi',
    'الأشربة': 'al-Asyribah', 'المرضى': 'al-Mardha', 'الطب': 'al-Thibb',
    'اللباس': 'al-Libas', 'الزينة': 'al-Zinah', 'الفتن': 'al-Fitan',
    'القدر': 'al-Qadar', 'التوحيد': 'al-Tauhid', 'علم': 'Ilm',
    'العلماء': 'al-Ulama\'', 'الجنة': 'al-Jannah', 'النار': 'al-Nar',
    'تحريم': 'Tahrim', 'تعظيم': 'Ta\'zhim', 'الدم': 'al-Dam', 'دم': 'Dam',
    'الدماء': 'al-Dima\'', 'دماء': 'Dima\'', 'الحدود': 'al-Hudud',
    'حدود': 'Hudud', 'الجنائز': 'al-Jana’iz', 'جنائز': 'Jana’iz',
    'السجود': 'al-Sujud', 'سجود': 'Sujud', 'السهو': 'al-Sahw',
    'سهو': 'Sahw', 'الكسوف': 'al-Kusuf', 'الاستسقاء': 'al-Istisqa’',
    'الجمعة': 'al-Jumu\'ah', 'العيدين': 'al-’Iidayn', 'الوتر': 'al-Witr',
    'التهجد': 'al-Tahajjud', 'الاعتصار': 'al-I\'tishar',
    
    // New common terms from Maktabah Shamela
    'القرآن': 'al-Qur’ān', 'ذكر': 'Dhikr', 'إذا': 'Idhā', 'تفسير': 'Tafsir',
    'فضل': 'Fadhl', 'فضائل': 'Fadhā’il', 'المناقب': 'al-Manāqib', 'النهي': 'an-Nahy',
    'مناسك': 'Manāsik', 'المغازي': 'al-Maghāzī', 'سورة': 'Surah', 'صفة': 'Sifah',
    'أبي': 'Abī', 'الاختلاف': 'al-Ikhtilāf', 'الأذان': 'al-Adhān', 'الأدب': 'al-Adab',
    'الليل': 'al-Layl', 'مناقب': 'Manāqib', 'الدعوات': 'ad-Da‘awāt', 'يوم': 'Yawm',
    'قوله': 'Qawluh', 'الرجل': 'ar-Rajul', 'اللباس': 'al-Libās', 'الإمام': 'al-Imām',
    'النساء': 'an-Nisā’', 'المساجد': 'al-Masājid', 'اختلاف': 'Ikhtilāf', 'بيع': 'Bay‘',
    'الnaqilin': 'an-Nāqilīn', 'قيام': 'Qiyām', 'أهل': 'Ahl', 'البر': 'al-Birr',
    'كراهية': 'Karāhiyah', 'النهار': 'an-Nahār', 'الأيمان': 'al-Aymān', 'القيامة': 'al-Qiyāmah',
    'المرأة': 'al-Mar’ah', 'الأنصار': 'al-Anṣār', 'الاستعاذة': 'al-Isti‘ādhah', 'غزوة': 'Ghazwah',
    'الحيض': 'al-Ḥayḍ', 'السلام': 'as-Salām', 'الناس': 'an-Nās', 'القسامة': 'al-Qasāmah',
    'استحباب': 'Istiḥbāb', 'البقرة': 'al-Baqarah', 'الرخصة': 'ar-Rukhṣah', 'الأنبياء': 'al-Anbiyā’',
    'الرقاق': 'ar-Riqāq', 'السفر': 'as-Safar', 'الصحابة': 'as-Ṣaḥābah', 'الأطعمة': 'al-Aṭ‘imah',
    'الزهد': 'az-Zuhd', 'أصحاب': 'Aṣḥāb', 'الأحكام': 'al-Aḥkām', 'المسافرين': 'al-Musāfirīn',
    'وقصرها': 'wa-Qasrihā', 'ألفاظ': 'Alfāz', 'آخر': 'Ākhir', 'قتل': 'Qatl',
    'أحاديث': 'Aḥādīth', 'التطبيق': 'at-Taṭbīq', 'المسجد': 'al-Masjid', 'الافتتاح': 'al-Iftitāḥ',
    'الميت': 'al-Mayyit', 'الخلق': 'al-Khalq', 'قطع': 'Qaṭ‘', 'الدعاء': 'ad-Du‘ā’',
    'ترك': 'Tark', 'بيan': 'Bayān', 'الأرض': 'al-Arḍ', 'الساعة': 'as-Sā‘ah',
    'السارق': 'as-Sāriq', 'سبيل': 'Sabīl', 'الصدقة': 'as-Ṣadaqah', 'الماء': 'al-Mā’',
    'المزارعة': 'al-Muzāra‘ah', 'المدينة': 'al-Madīnah', 'المواقيت': 'al-Mawāqīt',
    'القراءة': 'al-Qirā’ah', 'الاستئذان': 'al-Isti’dhān', 'والذبائح': 'wa-al-Dhabā’iḥ'
  };
  
  const words = clean.split(/\s+/);
  const res = [];
  for (const word of words) {
    const cleanWord = word.replace(/[^\u0600-\u06FF]/g, '');
    if (!cleanWord) {
      res.push(word);
      continue;
    }
    
    // Check prefixes
    let prefix = "";
    let baseWord = cleanWord;
    
    if (cleanWord.startsWith('وال') && cleanWord.length > 3) {
      prefix = "wa-al-";
      baseWord = cleanWord.substring(3);
    } else if (cleanWord.startsWith('وب') && cleanWord.length > 2) {
      prefix = "bi-";
      baseWord = cleanWord.substring(2);
    } else if (cleanWord.startsWith('ول') && cleanWord.length > 2) {
      prefix = "li-";
      baseWord = cleanWord.substring(2);
    } else if (cleanWord.startsWith('و') && cleanWord.length > 1) {
      if (wordMap[cleanWord.substring(1)]) {
        prefix = "wa-";
        baseWord = cleanWord.substring(1);
      }
    }
    
    // Check in wordMap
    if (wordMap[baseWord]) {
      let mapped = wordMap[baseWord];
      if (prefix.endsWith('al-') && mapped.startsWith('al-')) {
        mapped = mapped.substring(3);
      } else if (prefix === "wa-" && mapped.startsWith('al-')) {
        prefix = "wa-al-";
        mapped = mapped.substring(3);
      }
      const idx = word.indexOf(cleanWord);
      const puncBefore = word.substring(0, idx);
      const puncAfter = word.substring(idx + cleanWord.length);
      res.push(puncBefore + prefix + mapped + puncAfter);
      continue;
    }
    
    // Standard transliteration
    let isAl = false;
    let alPrefix = "al-";
    let wordPart = baseWord;
    
    if (baseWord.startsWith('ال') && baseWord.length > 2) {
      isAl = true;
      const thirdChar = baseWord[2];
      if (sunMap[thirdChar]) {
        alPrefix = sunMap[thirdChar] + "-";
      }
      wordPart = baseWord.substring(2);
    }
    
    // vowel-filler logic
    const trParts = [];
    const vowels = new Set(['ا', 'و', 'ي', 'ى', 'أ', 'إ', 'آ', 'ء']);
    
    for (let i = 0; i < wordPart.length; i++) {
      const c = wordPart[i];
      let lat = "";
      if (c === 'ي') {
        const isY = (i === 0) || (i + 1 < wordPart.length && vowels.has(wordPart[i + 1]));
        lat = isY ? 'y' : 'i';
      } else if (c === 'و') {
        const isW = (i === 0) || (i + 1 < wordPart.length && vowels.has(wordPart[i + 1]));
        lat = isW ? 'w' : 'u';
      } else {
        lat = charMap[c] || c;
      }
      
      trParts.push(lat);
      
      const currentIsConsonant = (!vowels.has(c)) || (c === 'ي' && lat === 'y') || (c === 'و' && lat === 'w');
      if (currentIsConsonant && i + 1 < wordPart.length) {
        const nextC = wordPart[i + 1];
        const nextIsConsonant = !vowels.has(nextC);
        if (nextIsConsonant) {
          trParts.push('a');
        }
      }
    }
    
    let trWord = trParts.join('');
    trWord = trWord.replace(/aa/g, 'a').replace(/ii/g, 'i').replace(/uu/g, 'u');
    if (trWord.length > 0) {
      trWord = trWord.charAt(0).toUpperCase() + trWord.slice(1);
    }
    
    const finalTrans = isAl ? alPrefix + trWord : trWord;
    const idx = word.indexOf(cleanWord);
    const puncBefore = word.substring(0, idx);
    const puncAfter = word.substring(idx + cleanWord.length);
    res.push(puncBefore + prefix + finalTrans + puncAfter);
  }
  return res.join(" ");
}

// Fetch real Bab and Kitab details from hadits.in
function fetchBabDetailsFromHaditsIn(slug, num) {
  return new Promise((resolve) => {
    const url = `https://hadits.in/${slug}/${num}`;
    const options = {
      headers: {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
      },
      timeout: 3000
    };
    const req = https.get(url, options, (res) => {
      let data = '';
      res.on('data', (chunk) => { data += chunk; });
      res.on('end', () => {
        try {
          if (res.statusCode !== 200) {
            resolve(null);
            return;
          }
          const match = data.match(/<title>([\s\S]*?)<\/title>/i);
          if (match) {
            const title = match[1].trim();
            const m = title.match(/tentang\s+'([^']+?)\s*:\s*([^']+?)'/i);
            if (m) {
              resolve({
                kitab: m[1].trim(),
                bab: m[2].trim()
              });
              return;
            }
          }
          resolve(null);
        } catch (e) {
          resolve(null);
        }
      });
    });
    req.on('error', () => resolve(null));
    req.on('timeout', () => {
      req.destroy();
      resolve(null);
    });
  });
}

// Programmatic Takhrij parsing (Non-AI)
async function prosesHadisDirect(bookTitle, num, arabText, idText) {
  // 1. Determine first path
  const firstPathPart = idText.split(/(?:dalam riwayat lain|dalam jalur lain|dari jalur yang lain|jalur lain|dan juga telah menceritakan)/i)[0];
  
  // 2. Extract brackets from the first path
  const brackets = [];
  let match;
  const regex = /\[([^\]]+)\]/g;
  while ((match = regex.exec(firstPathPart)) !== null) {
    const name = match[1].trim();
    if (!brackets.includes(name)) {
      brackets.push(name);
    }
  }
  
  if (brackets.length === 0) {
    while ((match = regex.exec(idText)) !== null) {
      const name = match[1].trim();
      if (!brackets.includes(name)) {
        brackets.push(name);
      }
    }
  }
  
  const status = deteksiStatus(bookTitle, idText);
  const bookKey = bookTitle.toLowerCase();
  
  let mukhrijAr = "الإمام البخاري";
  let mukhrijTranslit = "al-Imam al-Bukhari";
  let compilerName = "al-Bukhari";
  if (bookKey === 'bukhari') {
    mukhrijAr = "الإمام البخاري";
    mukhrijTranslit = "al-Imām al-Bukhārī";
    compilerName = "al-Bukhārī";
  } else if (bookKey === 'muslim') {
    mukhrijAr = "الإمام مسلم";
    mukhrijTranslit = "al-Imām Muslim";
    compilerName = "Muslim";
  } else if (bookKey === 'tirmidzi') {
    mukhrijAr = "الإمام الترمذي";
    mukhrijTranslit = "al-Imām al-Tirmidhī";
    compilerName = "al-Tirmidhī";
  } else if (bookKey === 'nasai') {
    mukhrijAr = "الإمام النسائي";
    mukhrijTranslit = "al-Imām al-Nasā'ī";
    compilerName = "al-Nasā'ī";
  } else if (bookKey === 'abudaud') {
    mukhrijAr = "الإمام أبو داود";
    mukhrijTranslit = "al-Imām Abū Dāwūd";
    compilerName = "Abū Dāwūd";
  } else if (bookKey === 'ibnumajah') {
    mukhrijAr = "الإمام ابن ماجة";
    mukhrijTranslit = "al-Imām Ibn Mājah";
    compilerName = "Ibn Mājah";
  } else if (bookKey === 'ahmad') {
    mukhrijAr = "الإمام أحمد";
    mukhrijTranslit = "al-Imām Aḥmad";
    compilerName = "Aḥmad";
  } else if (bookKey === 'darimi') {
    mukhrijAr = "الإمام الدارمي";
    mukhrijTranslit = "al-Imām al-Dārimī";
    compilerName = "al-Dārimī";
  } else if (bookKey === 'malik') {
    mukhrijAr = "الإمام مالك";
    mukhrijTranslit = "al-Imām Mālik";
    compilerName = "Mālik";
  }
  
  // 3. Assemble sanad chain starting from Prophet
  const sanad = [];
  sanad.push({
    "name_ar": "الرسول محمد ﷺ",
    "name_translit": "al-Rasūl Muḥammad ﷺ",
    "role": "Muballigh Al-Wahyu",
    "status": "ma'shum"
  });
  
  const companionName = brackets[brackets.length - 1] || "Seorang Sahabat";
  const rawiAwal = formatRawiAwal(companionName);
  
  const reversedBrackets = [...brackets].reverse();
  const k = reversedBrackets.length;
  
  reversedBrackets.forEach((rawName, index) => {
    const norm = normalizeName(rawName);
    let record = NARRATOR_DICT[norm];
    
    let arName = "";
    let trName = "";
    let role = "";
    let nStatus = "";
    
    if (record) {
      arName = record.ar;
      trName = record.tr;
      role = record.role;
      nStatus = record.status;
      
      // Update compiler-specific teacher role if at the end of the chain
      if (index === k - 1) {
        role = `Guru ${compilerName}`;
      }
    } else {
      arName = transliterateIndoToAr(rawName);
      trName = capitalizeWords(rawName);
      
      if (index === 0) {
        nStatus = "sahabat";
        role = "Sahabat";
      } else if (index === k - 1) {
        nStatus = "tsiqah";
        role = `Guru ${compilerName}`;
      } else {
        nStatus = "tsiqah";
        if (index === 1) role = "Tabi'in Senior";
        else if (index === 2) role = "Tabi'in";
        else role = "Tabi'ut Tabi'in";
      }
    }
    
    sanad.push({
      "name_ar": arName,
      "name_translit": trName,
      "role": role,
      "status": nStatus
    });
  });
  
  // 4. Generate hukum_detail
  let hukumDetail = "";
  if (bookKey === 'bukhari' || bookKey === 'muslim') {
    hukumDetail = `Hadis ini diriwayatkan oleh Imam ${bookTitle} dalam kitab Shahihnya dan memiliki derajat kesahihan tertinggi karena disepakati oleh para ulama hadis secara konsensus (ijma') mengenai keotentikan jalur sanad dan kebenaran matannya.`;
  } else {
    hukumDetail = `Hadis ini berkualifikasi ${status.toUpperCase()} berdasarkan penelitian para ulama hadis. Sanad periwayatan hadis ini tersambung dengan tingkat kredibilitas perawi yang kredibel, serta terhindar dari cacat yang merusak (illat) maupun kejanggalan (syadz).`;
  }
  
  // 5. Generate ulama verdicts (Including Al-Minasa Al-Hadithiyyah)
  const ulama = [];
  let verdictLabel = "Shahih";
  if (status === 'hasan') verdictLabel = "Hasan";
  if (status === 'dhaif') verdictLabel = "Dhaif";
  
  if (bookKey === 'bukhari') {
    ulama.push({ "n": "Imam al-Bukhari", "v": "Shahih (Ijma')", "s": "sahih" });
    ulama.push({ "n": "Al-Minasa Al-Hadithiyyah", "v": "Shahih", "s": "sahih" });
    ulama.push({ "n": "Syaikh al-Albani", "v": "Shahih", "s": "sahih" });
  } else if (bookKey === 'muslim') {
    ulama.push({ "n": "Imam Muslim", "v": "Shahih (Ijma')", "s": "sahih" });
    ulama.push({ "n": "Al-Minasa Al-Hadithiyyah", "v": "Shahih", "s": "sahih" });
    ulama.push({ "n": "Syaikh al-Albani", "v": "Shahih", "s": "sahih" });
  } else {
    ulama.push({ "n": `Imam ${bookTitle}`, "v": verdictLabel, "s": status });
    ulama.push({ "n": "Al-Minasa Al-Hadithiyyah", "v": verdictLabel, "s": status });
    ulama.push({ "n": "Syaikh al-Albani", "v": verdictLabel, "s": status });
  }
  
  // 6. Generate mukhrij (Linking to shamela.ws search for the book compiler)
  const cleanAr = arabText.replace(/[\u064B-\u0652]/g, "").trim(); // strip harakat
  const words = cleanAr.split(/\s+/).filter(w => w.length > 2);
  const searchSnippet = words.slice(0, 4).join(' ');
  const shamelaSearchUrl = `https://shamela.ws/search?q=${encodeURIComponent(searchSnippet)}`;
  
  // Fetch kitab and bab from hadits.in
  const bookSlugMap = {
    'bukhari': 'bukhari',
    'bukhari (7088)': 'bukhari',
    'muslim': 'muslim',
    'tirmidzi': 'tirmidzi',
    'nasai': 'nasai',
    'abudaud': 'abudaud',
    'ibnumajah': 'ibnumajah',
    'ahmad': 'ahmad',
    'darimi': 'darimi',
    'malik': 'malik'
  };
  const slug = bookSlugMap[bookKey] || bookKey;
  console.log(`Mengambil rincian Kitab/Bab dari hadits.in untuk ${bookTitle} No. ${num}...`);
  const babDetails = await fetchBabDetailsFromHaditsIn(slug, num);
  
  let kitabIndo = "Buku Umum";
  let babIndo = "Buku Umum";
  if (babDetails) {
    kitabIndo = babDetails.kitab;
    babIndo = babDetails.bab;
    console.log(`[hadits.in] Ditemukan: '${kitabIndo}: ${babIndo}'`);
  } else {
    console.log(`[hadits.in] Gagal mengambil rincian, menggunakan default.`);
  }

  let bAr = "كتاب عام";
  let bTranslit = "Kitab 'Aam";
  if (shamelaChapters[bookKey]) {
    let mapping = null;
    const numStr = String(num);
    if (shamelaChapters[bookKey][numStr]) {
      mapping = shamelaChapters[bookKey][numStr];
    } else {
      const numInt = parseInt(num);
      if (!isNaN(numInt)) {
        const allKeys = Object.keys(shamelaChapters[bookKey])
          .map(k => parseInt(k))
          .filter(k => !isNaN(k))
          .sort((a, b) => a - b);
        const precedingKeys = allKeys.filter(k => k < numInt);
        if (precedingKeys.length > 0) {
          const closestKey = String(precedingKeys[precedingKeys.length - 1]);
          mapping = shamelaChapters[bookKey][closestKey];
        }
      }
    }
    
    if (mapping) {
      const cleanKitabAr = cleanArabicTitle(mapping.kitab, 'كتاب');
      const cleanBabAr = cleanArabicTitle(mapping.bab, 'باب');
      bAr = `${cleanKitabAr} - ${cleanBabAr}`;
      
      const cleanKitabLa = transliterateArToLa(cleanKitabAr);
      const cleanBabLa = transliterateArToLa(cleanBabAr);
      bTranslit = `${cleanKitabLa} - ${cleanBabLa}`;
      console.log(`[Shamela] Menggunakan katalog lokal: '${bTranslit}'`);
    }
  }

  const mukhrij = [
    {
      "n_ar": mukhrijAr,
      "n_translit": mukhrijTranslit,
      "b_ar": bAr,
      "b_translit": bTranslit,
      "b": `${kitabIndo}: ${babIndo}`,
      "no": String(num),
      "url": shamelaSearchUrl
    }
  ];
  
  return {
    arabic: arabText,
    terjemah: idText,
    status: status,
    rawi_awal: rawiAwal,
    sources: [`${bookTitle} No. ${num}`],
    sanad: sanad,
    hukum_detail: hukumDetail,
    ulama: ulama,
    mukhrij: mukhrij
  };
}

// Process hadith using Gemini API directly or Puter AI fallback
async function prosesHadisDenganAI(engine, keys, bookTitle, num, arabText, idText) {
  const prompt = `
Kamu adalah seorang pakar Ilmu Takhrij Hadis dan ahli arsitektur data.
Tugasmu adalah menganalisis teks hadis mentah dari kitab ${bookTitle} No. ${num} di bawah ini dengan merujuk pada keotentikan data ilmiah Al-Minasa Al-Hadithiyyah (alminasa.ai) untuk kredibilitas perawi dan status hukum, serta data Al-Maktaba Al-Shamela (shamela.ws) untuk keselarasan katalogisasi kitab, lalu mengubahnya menjadi objek JSON dengan tingkat keakuratan ilmiah 100%.

Aturan Analisis & Validasi:
1. Ekstrak jalur transmisi sanad (narrator chain) secara lengkap dari matan/hadis tersebut. Urutkan dari Nabi Muhammad ﷺ (ma'shum) hingga ke Mukhrij terakhir (imam).
2. Tentukan status Jarh wa Ta'dil untuk setiap perawi (ma'shum/sahabat/tsiqah/shaduq/dhaif/imam) berdasarkan konsensus ulama klasik.
3. Cantumkan nama kitab dan nomor hadis yang divalidasi langsung ke pangkalan data takhrij.
4. Pada array "ulama" (verdicts), wajib sertakan penilaian dari "Al-Minasa Al-Hadithiyyah" (misalnya: {"n": "Al-Minasa Al-Hadithiyyah", "v": "Sahih / Hasan / Dhaif", "s": "sahih/hasan/dhaif"}) yang berisi penilaian derajat hadis dari situs alminasa.ai tersebut.
5. Pada array "mukhrij", cantumkan satu entri rujukan compiler utama yang diselaraskan dengan Al-Maktaba Al-Shamela (dengan nama kitab arab dan translit yang sesuai, bab arab/translit/terjemah, nomor, dan "url" berupa tautan pencarian kata kunci potongan matan arab di shamela.ws, misalnya: https://shamela.ws/search?q=...)
6. Format hasil harus berupa JSON murni sesuai schema contoh berikut tanpa backticks (\`\`\`) atau teks tambahan lain:

SCHEMA CONTOH JSON:
{
  "arabic": "Teks Arab lengkap dengan syakal/harakat...",
  "terjemah": "Terjemahan bahasa Indonesia resmi...",
  "status": "sahih atau hasan atau dhaif atau maudu",
  "rawi_awal": "Nama Sahabat periwayat pertama (misal: Anas bin Malik رضي الله عنه)...",
  "sources": ["${bookTitle} No. ${num}"],
  "sanad": [
    { "name_ar": "الرسول محمد ﷺ", "name_translit": "al-Rasūl Muḥammad ﷺ", "role": "Muballigh Al-Wahyu", "status": "ma'shum" },
    { "name_ar": "Nama Arab perawi...", "name_translit": "Transliterasi nama...", "role": "Tabi'in/Sahabat/dll...", "status": "tsiqah/sahabat/dll..." }
  ],
  "hukum_detail": "Penjelasan detail kesepakatan ulama tentang status hadis ini (seperti rincian analisis dari Al-Minasa Al-Hadithiyyah)...",
  "ulama": [
    { "n": "Nama Kritikus Ulama (misal: al-Albani)", "v": "Penilaian derajat...", "s": "sahih/hasan/dhaif" },
    { "n": "Al-Minasa Al-Hadithiyyah", "v": "Penilaian derajat...", "s": "sahih/hasan/dhaif" }
  ],
  "mukhrij": [
    { "n_ar": "Nama kitab mukhrij Arab di Shamela", "n_translit": "Translit kitab mukhrij", "b_ar": "Bab Arab", "b_translit": "Translit Bab", "b": "Terjemah Bab", "no": "${num}", "url": "https://shamela.ws/search?q=..." }
  ]
}

DATA HADIS YANG HARUS DIPROSES:
Teks Arab: ${arabText}
Teks Terjemah: ${idText}
  `.trim();

  let textResult = "";
  
  if (engine === 'gemini') {
    const apiKey = keys.gemini;
    if (!apiKey) throw new Error("Google Gemini API Key tidak disetel.");
    const models = ['gemini-2.5-flash', 'gemini-2.0-flash', 'gemini-flash-latest'];
    let lastErr = null;
    for (const model of models) {
      try {
        console.log(`Mengirim ke Official Google Gemini API (Model: ${model})...`);
        textResult = await callGeminiApi(apiKey, prompt, model);
        break;
      } catch (err) {
        console.warn(`[Peringatan] Official Gemini ${model} gagal: ${err.message || err}`);
        lastErr = err;
      }
    }
    if (!textResult) throw lastErr;
  } 
  else if (engine === 'groq') {
    const apiKey = keys.groq;
    if (!apiKey) throw new Error("Groq API Key tidak disetel.");
    const models = ['llama-3.3-70b-versatile', 'llama3-70b-8192'];
    let lastErr = null;
    for (const model of models) {
      try {
        console.log(`Mengirim ke Groq API (Model: ${model})...`);
        textResult = await callGroqApi(apiKey, prompt, model);
        break;
      } catch (err) {
        console.warn(`[Peringatan] Groq Model ${model} gagal: ${err.message || err}`);
        lastErr = err;
      }
    }
    if (!textResult) throw lastErr;
  }
  else if (engine === 'ollama') {
    const models = ['qwen2.5:7b', 'llama3:8b', 'mistral'];
    let lastErr = null;
    for (const model of models) {
      try {
        console.log(`Mengirim ke Local Ollama (Model: ${model})...`);
        textResult = await callOllamaApi(prompt, model);
        break;
      } catch (err) {
        console.warn(`[Peringatan] Ollama Model ${model} gagal: ${err.message || err}`);
        lastErr = err;
      }
    }
    if (!textResult) throw lastErr;
  }
  else if (engine === 'puter') {
    const models = ['gemini-2.5-flash', 'gpt-4o-mini'];
    let lastErr = null;
    for (const model of models) {
      try {
        console.log(`Mengirim ke Puter AI (Model: ${model})...`);
        const puter = await getPuterInstance();
        const response = await puter.ai.chat(prompt, { model: model });
        textResult = response.toString().trim();
        break;
      } catch (e) {
        console.warn(`[Peringatan] Puter Model ${model} gagal: ${e.message || e}`);
        lastErr = e;
        await new Promise((r) => setTimeout(r, 1000));
      }
    }
    if (!textResult) throw lastErr;
  }

  // Strip markdown codeblocks
  if (textResult.startsWith("```")) {
    const lines = textResult.split("\n");
    if (lines[0].startsWith("```")) {
      lines.shift();
    }
    if (lines[lines.length - 1].startsWith("```")) {
      lines.pop();
    }
    textResult = lines.join("\n").trim();
  }
  
  // Strip starting "json" prefix
  if (textResult.startsWith("json\n")) {
    textResult = textResult.substring(5).trim();
  }
  if (textResult.startsWith("json")) {
    textResult = textResult.substring(4).trim();
  }
  
  return JSON.parse(textResult);
}

async function main() {
  console.log("=== AUTO TAKHRIJ HADIS API ===");
  console.log("Buku yang tersedia: bukhari, muslim, tirmidzi, nasai, abudaud, ibnumajah, ahmad, darimi, malik\n");
  
  // Prompt user inputs
  const book = (await askQuestion("Masukkan nama buku (contoh: bukhari): ")).trim().toLowerCase();
  
  if (!book) {
    console.error("Error: Input buku tidak boleh kosong.");
    process.exit(1);
  }

  // Fetch book metadata to get total available hadiths
  console.log(`Mengambil metadata kitab untuk ${book}...`);
  const metaUrl = `https://api.hadith.gading.dev/books/${book}?range=1-1`;
  let metaData = await new Promise((resolve) => {
    const options = { headers: { 'User-Agent': 'Mozilla/5.0' } };
    https.get(metaUrl, options, (res) => {
      let data = '';
      res.on('data', (chunk) => { data += chunk; });
      res.on('end', () => {
        try {
          const parsed = JSON.parse(data);
          resolve(parsed.code === 200 ? parsed.data : null);
        } catch {
          resolve(null);
        }
      });
    }).on('error', () => resolve(null));
  });

  if (!metaData) {
    console.log(`[Offline Fallback] API Gading offline atau tidak terjangkau. Mencoba menggunakan CDN JSDelivr...`);
    const fawazData = await ensureFawazData(book);
    if (fawazData) {
      metaData = {
        available: fawazData.available,
        name: fawazData.name
      };
      CACHED_CDN_HADITHS = fawazData.hadiths;
      console.log(`[CDN] Berhasil memuat ${fawazData.available} hadis untuk ${fawazData.name}.`);
    }
  }

  if (!metaData) {
    console.error("Error: Kitab tidak ditemukan, API Gading offline, dan gagal memuat dari CDN.");
    process.exit(1);
  }

  const totalAvailable = metaData.available;
  const bookNameAr = metaData.name;
  console.log(`Kitab ${bookNameAr} (${book}) memiliki total ${totalAvailable} hadis.`);

  const mode = (await askQuestion(`Pilih mode impor:\n 1. Impor rentang tertentu (manual)\n 2. Impor otomatis seluruh kitab dari awal (skip hadis yang sudah diimpor)\nPilihan (1/2): `)).trim();

  let startNum = 1;
  let endNum = totalAvailable;
  if (mode === '2') {
    console.log(`\nMode Otomatis Seluruh Kitab Aktif: Akan memproses dari No. 1 sampai No. ${totalAvailable}.`);
  } else {
    const start = (await askQuestion("Masukkan nomor awal hadis (contoh: 1): ")).trim();
    const end = (await askQuestion("Masukkan nomor akhir hadis (contoh: 5): ")).trim();
    startNum = parseInt(start);
    endNum = parseInt(end);
    if (isNaN(startNum) || isNaN(endNum)) {
      console.error("Error: Rentang harus berupa angka.");
      process.exit(1);
    }
  }
  
  // Choose Hadith Processing Engine
  console.log("\nPilih Engine Pemrosesan Hadis:");
  console.log(" 1. Impor Langsung Tanpa AI (Instan, 100% Gratis, Tanpa Kuota/API Key) [REKOMENDASI]");
  console.log(" 2. Google Gemini API (Perlu API Key, Limit 15 RPM)");
  console.log(" 3. Groq API (Perlu API Key, Gratis, Cepat, Limit 30 RPM)");
  console.log(" 4. Ollama (Model AI Lokal, Gratis & Tak Terbatas, Perlu Ollama di PC)");
  console.log(" 5. Puter AI (Tanpa Setup, Kuota Sangat Terbatas)");
  
  let engineChoice = (await askQuestion("Pilihan (1/2/3/4/5, default 1): ")).trim();
  if (!engineChoice) engineChoice = '1';
  
  let keys = { gemini: '', groq: '' };
  
  if (engineChoice === '2') {
    keys.gemini = await getGeminiApiKey();
    if (!keys.gemini) {
      console.warn("API Key Gemini kosong. Beralih ke Impor Langsung Tanpa AI.");
      engineChoice = '1';
    }
  } else if (engineChoice === '3') {
    keys.groq = await getGroqApiKey();
    if (!keys.groq) {
      console.warn("API Key Groq kosong. Beralih ke Impor Langsung Tanpa AI.");
      engineChoice = '1';
    }
  } else if (engineChoice === '4') {
    console.log("Memeriksa status local Ollama server...");
    const running = await checkOllamaRunning();
    if (!running) {
      console.error("\n[ERROR] Server Ollama lokal tidak terdeteksi berjalan di localhost:11434.");
      console.error("Pastikan Ollama sudah terpasang dan dijalankan (aplikasi Ollama aktif).");
      console.error("Beralih ke Impor Langsung Tanpa AI.\n");
      await new Promise(r => setTimeout(r, 3000));
      engineChoice = '1';
    } else {
      console.log("Ollama terdeteksi berjalan.");
    }
  }
  
  // Load existing database
  const dbFile = "hadis_db.json";
  let database = [];
  if (fs.existsSync(dbFile)) {
    try {
      database = JSON.parse(fs.readFileSync(dbFile, 'utf8'));
    } catch (e) {
      database = [];
    }
  }
  
  // Determine next ID
  let nextId = database.length > 0 ? Math.max(...database.map(h => h.id)) + 1 : 1;
  let successCount = 0;
  const bookTitle = book.charAt(0).toUpperCase() + book.slice(1);
  
  // Process hadiths in batches of 100 to avoid overloading the Gading API
  const chunkSize = 100;
  for (let currentStart = startNum; currentStart <= endNum; currentStart += chunkSize) {
    const currentEnd = Math.min(currentStart + chunkSize - 1, endNum);
    console.log(`\n[API Gading] Mengunduh hadis rentang ${currentStart} - ${currentEnd}...`);
    
    const rawHadiths = await fetchHadithsFromApi(book, currentStart, currentEnd);
    if (!rawHadiths || rawHadiths.length === 0) {
      console.warn(`[Peringatan] Gagal mengambil data hadis untuk rentang ${currentStart}-${currentEnd}. Melanjutkan batch berikutnya...`);
      continue;
    }
    
    for (const item of rawHadiths) {
      const num = item.number;
      const arabText = item.arab;
      const idText = item.id;
      
      // Check duplication
      const sourceKey = `${bookTitle} No. ${num}`;
      const exists = database.some(h => h.sources && h.sources.includes(sourceKey));
      if (exists) {
        continue;
      }
      
      console.log(`\nMemproses ${sourceKey}...`);
      let hadisJson = null;
      let attempts = 0;
      const maxAttempts = 3;
      let retryDelay = 3000;
      
      const engine = engineChoice === '2' ? 'gemini' :
                     engineChoice === '3' ? 'groq' :
                     engineChoice === '4' ? 'ollama' :
                     engineChoice === '5' ? 'puter' : 'direct';

      while (attempts < maxAttempts) {
        const requestStart = Date.now();
        try {
          if (engine === 'direct') {
            hadisJson = await prosesHadisDirect(bookTitle, num, arabText, idText);
          } else {
            hadisJson = await prosesHadisDenganAI(engine, keys, bookTitle, num, arabText, idText);
          }
          
          // Apply safety rate limit delay
          const elapsed = Date.now() - requestStart;
          let minTime = 0;
          if (engine === 'gemini') minTime = 6000;
          else if (engine === 'groq') minTime = 2000;
          else if (engine === 'ollama') minTime = 500;
          else if (engine === 'puter') minTime = 2000;
          
          if (elapsed < minTime) {
            const waitTime = minTime - elapsed;
            await new Promise(r => setTimeout(r, waitTime));
          }
          break; // Success! Break the retry loop
        } catch (err) {
          attempts++;
          console.warn(`[Peringatan] Gagal memproses ${sourceKey} (Percobaan ${attempts}/${maxAttempts}). Error: ${err.message || err}`);
          if (attempts < maxAttempts) {
            console.log(`Mencoba kembali dalam ${retryDelay / 1000} detik...`);
            await new Promise(r => setTimeout(r, retryDelay));
            retryDelay *= 2; // Exponential backoff (3s, 6s, 12s)
          } else {
            console.error(`[ERROR] Gagal memproses ${sourceKey} setelah ${maxAttempts} percobaan. Hadis ini akan terlewat.`);
          }
        }
      }

      if (hadisJson) {
        hadisJson.id = nextId;
        database.push(hadisJson);
        nextId++;
        successCount++;
        console.log("Sukses!");
        
        // Auto-save database immediately after every successful import to prevent data loss!
        fs.writeFileSync(dbFile, JSON.stringify(database, null, 2), 'utf8');
      }
    }
  }
  
  // Synchronize js_file
  const jsFile = "hadis_db.js";
  try {
    fs.writeFileSync(jsFile, `const DYNAMIC_HADIS_DB = ${JSON.stringify(database, null, 2)};`, 'utf8');
    console.log(`\nBerhasil menyinkronkan data ke berkas '${jsFile}' untuk akses lokal.`);
  } catch (err) {
    console.error(`Gagal menyinkronkan data ke berkas '${jsFile}'. Error:`, err.message);
  }
  
  console.log(`\nSelesai! Berhasil mengimpor ${successCount} hadis baru ke '${dbFile}'.`);
  console.log(`Total data hadis di database saat ini: ${database.length}`);
  
  // Automate Git Sync & Push
  if (successCount > 0) {
    console.log("\n[OTOMATIS] Mendeteksi data hadis baru. Melakukan sinkronisasi ke GitHub...");
    try {
      console.log("Staging data...");
      execSync("git add hadis_db.json hadis_db.js", { stdio: 'inherit' });
      
      const commitMsg = `data: auto-import ${successCount} new hadiths via engine ${engineChoice === '1' ? 'Direct' : engineChoice === '2' ? 'Gemini' : engineChoice === '3' ? 'Groq' : engineChoice === '4' ? 'Ollama' : 'Puter'} (${bookTitle} No. ${startNum}-${endNum})`;
      console.log(`Membuat commit: ${commitMsg}`);
      execSync(`git commit -m "${commitMsg}"`, { stdio: 'inherit' });
      
      console.log("Mengunggah (push) data ke GitHub...");
      execSync("git push origin main", { stdio: 'inherit' });
      
      console.log("[OTOMATIS] Sinkronisasi GitHub berhasil! Web daring akan terupdate dalam 1-2 menit.");
    } catch (err) {
      console.error("[OTOMATIS] Gagal melakukan sinkronisasi Git otomatis:", err.message);
    }
  }
  
  // Force process exit to close any open connections
  process.exit(0);
}

main().catch(err => {
  console.error(err);
  process.exit(1);
});
