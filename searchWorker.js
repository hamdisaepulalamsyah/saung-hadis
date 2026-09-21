// ==========================================================================
// SAUNG HADIS · HIGH-PERFORMANCE BACKGROUND SEARCH WORKER (v100)
// Executes Arabic & Indonesian FTS without blocking the main UI thread.
// ==========================================================================

let HADIS_STORE = [];
let FTS_STORE = null;

function normalizeArabic(text) {
  if (!text) return "";
  if (typeof text !== 'string') text = String(text);
  return text
    .trim()
    .replace(/[\u064B-\u0652]/g, "")
    .replace(/[أإآ]/g, "ا")
    .replace(/ى/g, "ي")
    .replace(/ة/g, "ه")
    .toLowerCase();
}

function normalizeIndonesian(text) {
  if (!text) return "";
  if (typeof text !== 'string') text = String(text);
  if (!/[^\x20-\x7E]/.test(text)) {
    return text.toLowerCase().replace(/[-'`’‘]/g, "");
  }
  return text
    .toLowerCase()
    .replace(/[-'`’‘]/g, "")
    .replace(/ṣ/g, "s").replace(/ḥ/g, "h").replace(/ṭ/g, "t").replace(/ḍ/g, "d").replace(/ẓ/g, "z")
    .replace(/ā/g, "a").replace(/ī/g, "i").replace(/ū/g, "u")
    .normalize("NFD").replace(/[\u0300-\u036f]/g, "")
    .trim();
}

function normalizeStatus(status) {
  if (!status || typeof status !== 'string') return 'sahih';
  const norm = status.toLowerCase().trim().replace(/[-_]/g, ' ');
  if (norm.includes('hasan shahih') || norm.includes('hasan sahih')) return 'hasan_sahih';
  if (norm.includes('shahih') || norm.includes('sahih')) return 'sahih';
  if (norm.includes('hasan')) return 'hasan';
  if (norm.includes('dhaif') || norm.includes('daif')) return 'dhaif';
  if (norm.includes('maudhu') || norm.includes('palsu') || norm.includes('mawdhu')) return 'maudu';
  return 'sahih';
}

self.addEventListener('message', (event) => {
  const data = event.data;
  if (!data) return;

  if (data.type === 'INIT_DB') {
    HADIS_STORE = data.db || [];
    FTS_STORE = data.fts || null;
    self.postMessage({ type: 'INIT_DONE', count: HADIS_STORE.length });
    return;
  }

  // Optimasi (v127): index FTS dikirim terpisah & opsional (bisa besar).
  if (data.type === 'INIT_FTS') {
    FTS_STORE = data.fts || null;
    self.postMessage({ type: 'FTS_DONE', count: FTS_STORE ? Object.keys(FTS_STORE).length : 0 });
    return;
  }

  if (data.type === 'SEARCH') {
    const { query, filter, searchId } = data;
    if (!query) {
      self.postMessage({ type: 'SEARCH_RESULTS', searchId, resultIds: [], total: 0 });
      return;
    }

    const normQ = normalizeArabic(query);
    const normIdQ = normalizeIndonesian(query);
    const hasArabic = /[\u0600-\u06FF]/.test(query);
    const hasIndonesian = !hasArabic || /[a-zA-Z0-9]/.test(query);
    const activeFilter = filter || 'all';

    const matchedIds = [];
    const len = HADIS_STORE.length;

    for (let i = 0; i < len; i++) {
      const h = HADIS_STORE[i];

      // Karantina Integritas Data (Epik 1.1): Jangan tampilkan hadis yang matan dan terjemahannya sama-sama kosong
      const hasMatan = !!((h.arabic && h.arabic.trim()) || (h._normArabic && h._normArabic.trim()));
      const hasTerjemah = !!((h.terjemah && h.terjemah.trim() && !h.terjemah.toLowerCase().includes('belum tersedia')));
      if (!hasMatan && !hasTerjemah) {
        continue;
      }

      let matchQ = false;

      // Pelengkap teks-penuh FTS
      const ftsEntry = FTS_STORE ? FTS_STORE[String(h.id)] : null;

      if (hasArabic) {
        if (h._normArabic && h._normArabic.includes(normQ)) {
          matchQ = true;
        } else if (ftsEntry && ftsEntry[0] && ftsEntry[0].includes(normQ)) {
          matchQ = true;
        }
      }

      if (!matchQ && hasIndonesian) {
        if (h._normTerjemah && h._normTerjemah.includes(normIdQ)) {
          matchQ = true;
        } else if (h._normRawiAwal && h._normRawiAwal.includes(normIdQ)) {
          matchQ = true;
        } else if (h._normSources && h._normSources.some(s => s.includes(normIdQ))) {
          matchQ = true;
        } else if (ftsEntry && ftsEntry[1] && ftsEntry[1].includes(normIdQ)) {
          matchQ = true;
        }
      }

      if (matchQ) {
        if (activeFilter !== 'all') {
          const normStatus = normalizeStatus(h.status);
          let matchF = false;
          if (activeFilter === 'sahih') {
            matchF = (normStatus === 'sahih' || normStatus === 'hasan_sahih');
          } else if (activeFilter === 'hasan') {
            matchF = (normStatus === 'hasan' || normStatus === 'hasan_sahih');
          } else if (activeFilter === 'dhaif') {
            matchF = (normStatus === 'dhaif');
          } else if (activeFilter === 'maudu') {
            matchF = (normStatus === 'maudu');
          }
          if (!matchF) continue;
        }
        matchedIds.push(h.id);
      }
    }

    self.postMessage({
      type: 'SEARCH_RESULTS',
      searchId,
      resultIds: matchedIds,
      total: matchedIds.length
    });
  }
});
