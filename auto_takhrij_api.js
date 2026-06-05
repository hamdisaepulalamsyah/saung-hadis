const fs = require('fs');
const path = require('path');
const readline = require('readline');
const https = require('https');
const { execSync } = require('child_process');
const { init, getAuthToken } = require('@heyputer/puter.js/src/init.cjs');

// Prompt helper using readline
function askQuestion(query) {
  const rl = readline.createInterface({
    input: process.stdin,
    output: process.stdout,
  });
  return new Promise((resolve) => rl.question(query, (ans) => {
    rl.close();
    resolve(ans);
  }));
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
    console.log('[GEMINI API KEY] Opsional tapi Sangat Direkomendasikan');
    console.log('Untuk memproses banyak hadis sekaligus tanpa terhambat');
    console.log('limit kuota gratis Puter.js, silakan buat API Key');
    console.log('Google Gemini resmi Anda secara GRATIS di:');
    console.log(' 👉 https://aistudio.google.com/');
    console.log('------------------------------------------------------');
    console.log('TIPS CMD WINDOWS: Jika Anda kesulitan melakukan paste di');
    console.log('terminal CMD/PowerShell, silakan buat berkas/file baru');
    console.log('bernama \'.gemini_key\' di folder ini dan tempel kunci');
    console.log('API Anda langsung di sana, lalu jalankan ulang script.');
    console.log('======================================================\n');
    
    const ans = await askQuestion('Masukkan Google Gemini API Key (Tekan ENTER untuk pakai Puter.js): ');
    key = ans.trim();
    if (key) {
      fs.writeFileSync(keyPath, key, 'utf8');
      console.log('API Key disimpan secara aman di berkas lokal \'.gemini_key\'.\n');
    }
  }
  return key;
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

    req.on('error', (e) => reject(e));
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

// Fetch hadiths from Gading Hadith API
function fetchHadithsFromApi(book, start, end) {
  return new Promise((resolve) => {
    const url = `https://api.hadith.gading.dev/books/${book}?range=${start}-${end}`;
    console.log(`Mengunduh data hadis dari API: ${url}`);
    
    const options = {
      headers: {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
      }
    };
    
    https.get(url, options, (res) => {
      let data = '';
      res.on('data', (chunk) => { data += chunk; });
      res.on('end', () => {
        try {
          const rawData = JSON.parse(data);
          if (rawData.code === 200) {
            resolve(rawData.data.hadiths);
          } else {
            console.error(`API Error: ${rawData.message}`);
            resolve(null);
          }
        } catch (e) {
          console.error(`Gagal melakukan parse respons API: ${e.message}`);
          resolve(null);
        }
      });
    }).on('error', (err) => {
      console.error(`Gagal menghubungi API Hadis: ${err.message}`);
      resolve(null);
    });
  });
}

// Process hadith using Gemini API directly or Puter AI fallback
async function prosesHadisDenganAI(apiKey, bookTitle, num, arabText, idText) {
  const prompt = `
Kamu adalah seorang pakar Ilmu Takhrij Hadis dan ahli arsitektur data.
Tugasmu adalah menganalisis teks hadis mentah dari kitab ${bookTitle} No. ${num} di bawah ini, lalu mengubahnya menjadi objek JSON dengan tingkat keakuratan ilmiah 100%.

Aturan Analisis & Validasi:
1. Ekstrak jalur transmisi sanad (narrator chain) secara lengkap dari matan/hadis tersebut. Urutkan dari Nabi Muhammad ﷺ (ma'shum) hingga ke Mukhrij terakhir (imam).
2. Tentukan status Jarh wa Ta'dil untuk setiap perawi (ma'shum/sahabat/tsiqah/shaduq/dhaif/imam) berdasarkan konsensus ulama klasik.
3. Cantumkan nama kitab dan nomor hadis yang divalidasi langsung ke pangkalan data takhrij.
4. Format hasil harus berupa JSON murni sesuai schema contoh berikut tanpa backticks (\`\`\`) atau teks tambahan lain:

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
  "hukum_detail": "Penjelasan detail kesepakatan ulama tentang status hadis ini...",
  "ulama": [
    { "n": "Nama Kritikus Ulama (misal: al-Albani)", "v": "Penilaian derajat...", "s": "sahih/hasan/dhaif" }
  ],
  "mukhrij": [
    { "n_ar": "Nama kitab mukhrij Arab", "n_translit": "Translit kitab mukhrij", "b_ar": "Bab Arab", "b_translit": "Translit Bab", "b": "Terjemah Bab", "no": "${num}", "url": "https://dorar.net" }
  ]
}

DATA HADIS YANG HARUS DIPROSES:
Teks Arab: ${arabText}
Teks Terjemah: ${idText}
  `.trim();

  // Try direct official Gemini API if Key is available
  if (apiKey) {
    const officialModels = ['gemini-2.5-flash', 'gemini-2.0-flash', 'gemini-flash-latest', 'gemini-2.5-pro'];
    for (const model of officialModels) {
      try {
        console.log(`Mengirim ke Official Google Gemini API (Model: ${model})...`);
        const responseText = await callGeminiApi(apiKey, prompt, model);
        return JSON.parse(responseText);
      } catch (err) {
        console.warn(`[Peringatan] Official Gemini ${model} gagal: ${err.message || err}`);
      }
    }
    console.warn(`Seluruh model Google Gemini API resmi gagal. Mencoba beralih ke Puter.js...`);
  }

  // Fallback to Puter AI with automatic model fallback
  const models = ['gemini-2.5-flash', 'gpt-4o-mini'];
  let lastError = null;
  
  for (const model of models) {
    try {
      console.log(`Mengirim ke Puter AI (Model: ${model})...`);
      const puter = await getPuterInstance();
      const response = await puter.ai.chat(prompt, { model: model });
      let textResult = response.toString().trim();
      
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
      
      return JSON.parse(textResult);
    } catch (e) {
      console.warn(`[Peringatan] Puter Model ${model} gagal: ${e.message || e}`);
      lastError = e;
      // Wait 1 second before trying next model
      await new Promise((r) => setTimeout(r, 1000));
    }
  }
  
  throw new Error(`Semua model AI gagal memproses hadis. Error terakhir: ${lastError.message || lastError}`);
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
  const metaData = await new Promise((resolve) => {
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
    console.error("Error: Kitab tidak ditemukan atau API Gading offline.");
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
  
  // Load or prompt for Gemini API Key
  const geminiApiKey = await getGeminiApiKey();
  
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
      const maxAttempts = 5;
      let retryDelay = 5000;

      while (attempts < maxAttempts) {
        const requestStart = Date.now();
        try {
          hadisJson = await prosesHadisDenganAI(geminiApiKey, bookTitle, num, arabText, idText);
          
          // Apply strict 15 RPM rate limit if using Gemini API Key to prevent 429
          const elapsed = Date.now() - requestStart;
          const minTime = geminiApiKey ? 4200 : 2000;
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
            retryDelay *= 2; // Exponential backoff (5s, 10s, 20s, 40s)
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
      
      const commitMsg = `data: auto-import ${successCount} new hadiths via Google Gemini (${bookTitle} No. ${startNum}-${endNum})`;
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
