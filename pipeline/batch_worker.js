#!/usr/bin/env node
// =============================================================================
// pipeline/batch_worker.js — Worker Batch AI Otonom Saung Hadis
//
// Menerjemahkan dan mensyarah hadis nabawi dengan model AI 9router
// (default: Kira/glm-5.3-free) beraturan paten transliterasi syariat:
// - Transliterasi nama perawi & sahabat baku (ā, ī, ū, ‘ayn, ḥ, ṣ, ḍ, ṭ, ẓ)
// - Diksi syariat baku & takaran klasik (shā‘, mudd, dirham, dīnār)
// =============================================================================

const https = require('https');
const fs = require('fs');
const path = require('path');
const { execSync } = require('child_process');

const ROOT = 'c:/Users/Pyxis/Documents/saung-hadis';
const DB_PATH = path.join(ROOT, 'data/saung_master.db');
const CONFIG_PATH = path.join(ROOT, 'pipeline/ai_config.json');
const CHECKPOINT_PATH = path.join(ROOT, 'pipeline/batch_checkpoint.json');
const AI_JSON_PATH = path.join(ROOT, 'ai_translations_by_id.json');

function loadConfig() {
  if (fs.existsSync(CONFIG_PATH)) {
    try { return JSON.parse(fs.readFileSync(CONFIG_PATH, 'utf8')); } catch (e) {}
  }
  return {
    endpoint: "https://pyxisaja.my.id/v1",
    api_key: "***REMOVED***",
    default_model: "Th/deepseek-v4.1-flash:free"
  };
}

function loadCheckpoint() {
  if (fs.existsSync(CHECKPOINT_PATH)) {
    try { return JSON.parse(fs.readFileSync(CHECKPOINT_PATH, 'utf8')); } catch (e) {}
  }
  return { last_id: 0, processed_count: 0, errors_count: 0 };
}

function saveCheckpoint(cp) {
  fs.writeFileSync(CHECKPOINT_PATH, JSON.stringify(cp, null, 2), 'utf8');
}

const PROMPT_SYSTEM = `Kamu adalah pakar lughah Arab klasik dan muhaddith profesional Saung Hadis.
Tugasmu: Menerjemahkan hadis nabawi dengan standar keilmuan thurath tertinggi.

ATURAN PATEN TRANSLITERASI BAKU & STANDARISASI DIKSI SYARIAT (WAJIB DIPATUHI MUTLAK):

1. STANDARISASI TRANSLITERASI NAMA PERAWI & SAHABAT:
   - Gunakan transliterasi Arab-Latin baku berdiakritik:
     * Madd (panjang): ā, ī, ū (contoh: ‘Abdullāh, Abū Bakr, ‘Umar bin al-Khaṭṭāb, ‘Ā’isyah, ‘Uthmān, ‘Alī, Jābir bin ‘Abdillāh).
     * ‘Ayn (ع) = ‘ (contoh: ‘Abdullāh, ‘Alī, Mu‘āwiyah)
     * Hamzah (ء / أ) di tengah/akhir = ’ (contoh: al-Barā’, Qur’ān)
     * Ha pedas (ح) = ḥ (contoh: Muḥammad, al-Ḥasan, Isḥāq)
     * Kha (خ) = kh (contoh: Khadījah, al-Bukhārī)
     * Shad (ص) = ṣ (contoh: Abū Hurayrah, Ṣaḥābah)
     * Dhad (ض) = ḍ (contoh: Ramaḍān)
     * Tha (ط) = ṭ, Zha (ظ) = ẓ

2. STANDARISASI DIKSI SYARIAT & ISTILAH TAKARAN KLASIK:
   - Istilah syariat: ‘Iddah, Niṣāb, Ghanīmah, Zakāt al-Fiṭr, Tayammum, ‘Awrah, Muṣallā, Ghusl, Janābah, Ḥadath.
   - Istilah ukuran klasik wajib dijelaskan konversinya:
     * Shā‘ (صاع) = takaran 4 mudd (setara ± 2,5 – 3,0 kg beras / ± 2,75 liter).
     * Mudd (مد) = takaran dua telapak tangan sedang (setara ± 675 gram).
     * Dirham (درهم) = koin perak (setara ± 2,975 gram perak).
     * Dīnār (دينار) = koin emas (setara ± 4,25 gram emas).
     * Wasaq (وسق) = 60 shā‘ (setara ± 150 – 180 kg).

3. FORMAT OUTPUT MARKDOWN (WAJIB PERSIS):
## Terjemahan
[Teks terjemahan bahasa Indonesia yang fasih, agung, dan ilmiah dengan nama sahabat/perawi serta istilah syariat yang sudah dibakukan berdiakritik]

## Diksi Syariat & Mufrodat Kunci
- **[Istilah/Kata Arab]** (*transliterasi baku*) : [Makna syar'i dan penjelasan konversi takaran jika ada]

## Fawa'id & Intisari Hadis
1. **[Judul Poin Berbobot]** — [Uraian ilmiah dalil/hukum]
2. ...
`;

async function call9Router(cfg, model, arabicText) {
  return new Promise((resolve, reject) => {
    const postData = JSON.stringify({
      model: model || cfg.default_model,
      messages: [
        { role: 'system', content: PROMPT_SYSTEM },
        { role: 'user', content: `Hadis:\n${arabicText}` }
      ],
      max_tokens: 2000,
      temperature: 0.2
    });

    const parsedUrl = new URL(cfg.endpoint);
    const options = {
      hostname: parsedUrl.hostname,
      port: parsedUrl.port || 443,
      path: '/v1/chat/completions',
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${cfg.api_key}`,
        'Content-Length': Buffer.byteLength(postData),
        'User-Agent': 'SaungHadis-BatchWorker/1.0'
      },
      timeout: 120000
    };

    const req = https.request(options, (res) => {
      let body = '';
      res.on('data', chunk => body += chunk);
      res.on('end', () => {
        try {
          const clean = body.split('data: [DONE]')[0].trim();
          const parsed = JSON.parse(clean);
          const choice = parsed.choices && parsed.choices[0];
          let content = '';
          if (choice?.message?.content && choice.message.content.trim().length > 0) {
            content = choice.message.content.trim();
          } else if (choice?.message?.reasoning_content) {
            content = choice.message.reasoning_content.trim();
          }
          if (!content) {
            return reject(new Error('Respons kosong dari AI model.'));
          }
          resolve(content.trim());
        } catch (e) {
          reject(new Error(`Gagal parse respons JSON: ${e.message} (panjang: ${body.length})`));
        }
      });
    });

    req.on('error', (err) => reject(err));
    req.on('timeout', () => {
      req.destroy();
      reject(new Error('Koneksi timeout setelah 120s'));
    });

    req.write(postData);
    req.end();
  });
}

function parseAiOutput(raw) {
  let terjemahan = "";
  let fawaid = [];

  const mTerjemah = raw.match(/##\s*Terjemahan[^\n]*\s*\n([\s\S]*?)(?=\n##|---|$)/i) 
                 || raw.match(/\*\*Terjemahan[^\n]*\*\*:?\s*\n([\s\S]*?)(?=\n\*\*|\n##|---|$)/i)
                 || raw.match(/Terjemahan Bahasa Indonesia:?\s*\n([\s\S]*?)(?=\n\*\*|\n##|---|$)/i);
  if (mTerjemah && mTerjemah[1].trim().length > 10) {
    terjemahan = mTerjemah[1].replace(/^>\s*/gm, '').trim();
  } else {
    const parts = raw.split(/\n(?=##|\*\*[A-Z]|---)/);
    terjemahan = (parts[0] || raw).replace(/^>\s*/gm, '').trim();
  }

  const mFawaid = raw.match(/(?:##\s*Fawa['’]id|###\s*Makna Intinya|##\s*Intisari)[^\n]*\s*\n([\s\S]*?)(?=\n##|$)/i);
  const fSource = mFawaid ? mFawaid[1] : raw;
  const lines = fSource.trim().split('\n');
  for (const l of lines) {
    const cleanLine = l.trim();
    if (cleanLine.match(/^\d+\./) || cleanLine.startsWith('- ') || cleanLine.startsWith('• ')) {
      const item = cleanLine.replace(/^(\d+\.|\-|\•)\s*/, '').trim();
      if (item.length > 5) fawaid.push(item);
    }
  }

  return { terjemahan: terjemahan || raw.slice(0, 500), fawaid };
}

function fetchHadithBatch(startId, limit) {
  const scriptPath = path.join(ROOT, 'pipeline/db_helper.py');
  const result = execSync(`python "${scriptPath}" get ${startId} ${limit}`, { encoding: 'utf-8', maxBuffer: 10 * 1024 * 1024 });
  return JSON.parse(result.trim());
}

function updateHadithInDb(id, terjemahan, fawaid, model) {
  const fawaidStr = fawaid && fawaid.length ? JSON.stringify(fawaid) : null;
  const tempFile = path.join(ROOT, '.temp_update.json');
  fs.writeFileSync(tempFile, JSON.stringify({ id, terjemahan, fawaid: fawaidStr, model }), 'utf8');

  const scriptPath = path.join(ROOT, 'pipeline/db_helper.py');
  execSync(`python "${scriptPath}" update "${tempFile}"`, { encoding: 'utf-8' });
  try { fs.unlinkSync(tempFile); } catch (e) {}
}

function isHadithComplete(h) {
  if (!h.terjemah) return false;
  const t = h.terjemah.trim();
  if (t.length <= 30) return false;
  if (t.startsWith('[Translation') || t.startsWith('[full translation') || t.startsWith('[Terjemahan') || t.toLowerCase() === 'none') {
    return false;
  }
  if (!h.fawaid) return false;
  try {
    const fw = typeof h.fawaid === 'string' ? JSON.parse(h.fawaid) : h.fawaid;
    if (Array.isArray(fw) && fw.length === 0) return false;
  } catch (e) {
    if (h.fawaid.length <= 15) return false;
  }
  return true;
}

async function main() {
  const args = process.argv.slice(2);
  let limit = 10;
  let force = false;
  let smartSkip = true;
  let modelOverride = null;

  for (let i = 0; i < args.length; i++) {
    if (args[i] === '--limit' && args[i + 1]) limit = parseInt(args[++i], 10);
    else if (args[i] === '--force') force = true;
    else if (args[i] === '--no-skip') smartSkip = false;
    else if (args[i] === '--smart-skip') smartSkip = true;
    else if (args[i] === '--model' && args[i + 1]) modelOverride = args[++i];
  }

  const cfg = loadConfig();
  const model = modelOverride || cfg.default_model || 'Th/deepseek-v4.1-flash:free';
  const checkpoint = loadCheckpoint();
  let currentId = force ? 0 : (checkpoint.last_id || 0);

  console.log("=================================================================");
  console.log("🚀 WORKER BATCH TRANSLATOR AI (9router) — SMART AUTO-PILOT");
  console.log(`  Model        : ${model}`);
  console.log(`  Endpoint     : ${cfg.endpoint}`);
  console.log(`  Start from ID: ${currentId}`);
  console.log(`  Target Limit : ${limit === 0 ? 'Semua Hadis (Otonom Sampai Selesai)' : limit + ' hadis disempurnakan'}`);
  console.log(`  Smart Skip   : ${smartSkip && !force ? 'AKTIF (Hadis lengkap otomatis dilewati)' : 'NONAKTIF'}`);
  console.log("=================================================================");

  let aiJson = {};
  if (fs.existsSync(AI_JSON_PATH)) {
    try { aiJson = JSON.parse(fs.readFileSync(AI_JSON_PATH, 'utf8')); } catch (e) {}
  }

  let successCount = 0;
  let skippedCount = 0;
  let errorCount = 0;
  const CHUNK_SIZE = 100;

  outerLoop: while (true) {
    const hadiths = fetchHadithBatch(currentId, CHUNK_SIZE);
    if (!hadiths || hadiths.length === 0) {
      console.log("\n✅ Semua hadis dalam database telah diperiksa.");
      break;
    }

    for (const h of hadiths) {
      const hid = h.id;
      currentId = hid;

      // Smart Skip: jika hadis sudah lengkap sempurna, lewati langsung
      if (smartSkip && !force && isHadithComplete(h)) {
        skippedCount++;
        checkpoint.last_id = hid;
        checkpoint.skipped_count = (checkpoint.skipped_count || 0) + 1;
        if (skippedCount % 50 === 0 || hid % 50 === 0) {
          console.log(`  ⏩ [SMART SKIP] Melompati Hadis #${hid} (total dilewati: ${skippedCount})...`);
          checkpoint.last_updated = new Date().toISOString();
          saveCheckpoint(checkpoint);
        }
        continue;
      }

      console.log(`\n[Hadis #${hid}] ⚙️ Menyempurnakan via ${model}...`);
      const t0 = Date.now();

      try {
        const rawAi = await call9Router(cfg, model, h.matan_ar);
        const dur = ((Date.now() - t0) / 1000).toFixed(1);
        const { terjemahan, fawaid } = parseAiOutput(rawAi);

        const finalTerjemah = terjemahan || rawAi.slice(0, 500);

        // Simpan ke SQLite database
        updateHadithInDb(hid, finalTerjemah, fawaid, model);

        // Simpan ke ai_translations_by_id.json
        aiJson[String(hid)] = {
          terjemah: finalTerjemah,
          fawaid: fawaid,
          model: model,
          timestamp: new Date().toISOString()
        };

        checkpoint.last_id = hid;
        checkpoint.processed_count = (checkpoint.processed_count || 0) + 1;
        checkpoint.last_updated = new Date().toISOString();
        saveCheckpoint(checkpoint);

        console.log(`  ✓ Berhasil (#${hid}) dalam ${dur}s!`);
        console.log(`    Cuplikan: "${finalTerjemah.slice(0, 100).replace(/\n/g, ' ')}..."`);
        successCount++;

        // Cek jika batas limit hadis disempurnakan sudah tercapai
        if (limit > 0 && successCount >= limit) {
          console.log(`\n🎯 Target limit (${limit} hadis disempurnakan) tercapai.`);
          break outerLoop;
        }
      } catch (err) {
        const dur = ((Date.now() - t0) / 1000).toFixed(1);
        console.log(`  ✗ Gagal (#${hid}) [${dur}s]: ${err.message}`);
        checkpoint.errors_count = (checkpoint.errors_count || 0) + 1;
        checkpoint.last_id = hid;
        checkpoint.last_updated = new Date().toISOString();
        saveCheckpoint(checkpoint);
        errorCount++;
      }

      // Jeda halus antar panggilan model
      await new Promise(r => setTimeout(r, 1200));
    }
  }

  checkpoint.last_updated = new Date().toISOString();
  saveCheckpoint(checkpoint);
  fs.writeFileSync(AI_JSON_PATH, JSON.stringify(aiJson, null, 2), 'utf8');

  console.log("\n=================================================================");
  console.log(`🎉 BATCH WORKER SELESAI!`);
  console.log(`  Disempurnakan : ${successCount}`);
  console.log(`  Dilewati      : ${skippedCount}`);
  console.log(`  Gagal         : ${errorCount}`);
  console.log(`  Posisi ID     : #${checkpoint.last_id}`);
  console.log("=================================================================");
}

main().catch(err => {
  console.error("FATAL ERROR:", err);
  process.exit(1);
});
