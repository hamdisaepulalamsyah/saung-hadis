// ==========================================================================
// SAUNG HADIS · HIGH-PERFORMANCE BACKGROUND SEARCH WORKER (v185)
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
  let t = text.toLowerCase().replace(/[-'`’‘"()[\];:!?]/g, " ");
  t = t
    .replace(/ṣ/g, "s").replace(/ḥ/g, "h").replace(/ṭ/g, "t").replace(/ḍ/g, "d").replace(/ẓ/g, "z")
    .replace(/ā/g, "a").replace(/ī/g, "i").replace(/ū/g, "u")
    .normalize("NFD").replace(/[\u0300-\u036f]/g, "");
  t = t.replace(/\bsholat\b/g, 'shalat')
       .replace(/\bsolat\b/g, 'shalat')
       .replace(/\bsalat\b/g, 'shalat')
       .replace(/\bramadhan\b/g, 'ramadan');
  return t.replace(/\s+/g, " ").trim();
}

function cleanAscii(str) {
  if (!str) return "";
  return String(str)
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .toLowerCase()
    .replace(/[^a-z0-9]/g, '');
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

function parseBookNumberQuery(q) {
  if (!q) return null;
  const trimmed = q.trim();
  if (/^\d+$/.test(trimmed)) {
    return { book: null, no: trimmed };
  }
  const m = trimmed.match(/^([a-z\s]+?)\s*(?:no\.?|nomor|#)?\s*(\d+)$/i);
  if (m) {
    const b = cleanAscii(m[1]);
    const no = m[2];
    if (b.length >= 3 && no) {
      return { book: b, no: no };
    }
  }
  return null;
}

function hitungSkorRelevansi(h, isExactBookNum) {
  var s = 0;
  if (isExactBookNum) {
    s += 50000;
  }
  var no = null;
  var src = h.sources || [];
  for (var i = 0; i < src.length; i++) {
    var m = String(src[i]).match(/No\.\s*(\d+)/i);
    if (m) { var n = parseInt(m[1], 10); if (!isNaN(n)) { no = n; break; } }
  }
  s += (no !== null) ? Math.max(0, 1000 - no) : 0;
  if (h.arabic && h.arabic.length > 50) s += 2;
  return s;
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
    const bookNumQuery = parseBookNumberQuery(query);

    const matchedIds = [];
    const matchedScores = [];
    const len = HADIS_STORE.length;

    for (let i = 0; i < len; i++) {
      const h = HADIS_STORE[i];

      const hasMatan = !!((h.arabic && h.arabic.trim()) || (h._normArabic && h._normArabic.trim()));
      const hasTerjemah = !!((h.terjemah && h.terjemah.trim() && !h.terjemah.toLowerCase().includes('belum tersedia')));
      if (!hasMatan && !hasTerjemah) {
        continue;
      }

      let matchQ = false;
      let isExactBookNum = false;

      // 1. Pencocokan eksak pola nomor / kitab+nomor
      if (bookNumQuery && h.sources && h.sources.length > 0) {
        for (let j = 0; j < h.sources.length; j++) {
          const sRaw = String(h.sources[j]);
          const numMatch = sRaw.match(/No\.\s*(\d+)/i) || sRaw.match(/(\d+)/);
          const srcNo = numMatch ? numMatch[1] : '';
          if (srcNo === bookNumQuery.no) {
            if (!bookNumQuery.book) {
              matchQ = true;
              isExactBookNum = true;
              break;
            } else {
              const sClean = cleanAscii(sRaw);
              if (sClean.includes(bookNumQuery.book)) {
                matchQ = true;
                isExactBookNum = true;
                break;
              }
            }
          }
        }
      }

      // 2. Pencocokan teks Arab langsung
      if (!matchQ && hasArabic && normQ) {
        if (h._normArabic && h._normArabic.includes(normQ)) {
          matchQ = true;
        } else if (h.arabic && normalizeArabic(h.arabic).includes(normQ)) {
          matchQ = true;
        } else if (FTS_STORE && FTS_STORE[h.id] && FTS_STORE[h.id][0] && FTS_STORE[h.id][0].includes(normQ)) {
          matchQ = true;
        }
      }

      // 3. Pencocokan teks Indonesia
      if (!matchQ && hasIndonesian && normIdQ) {
        if (h._normTerjemah && h._normTerjemah.includes(normIdQ)) {
          matchQ = true;
        } else if (h.terjemah && normalizeIndonesian(h.terjemah).includes(normIdQ)) {
          matchQ = true;
        } else if (h._normRawiAwal && h._normRawiAwal.includes(normIdQ)) {
          matchQ = true;
        } else if (h._normSources && h._normSources.some(s => s.includes(normIdQ))) {
          matchQ = true;
        } else if (FTS_STORE && FTS_STORE[h.id] && FTS_STORE[h.id][1] && FTS_STORE[h.id][1].includes(normIdQ)) {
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
        matchedScores.push(hitungSkorRelevansi(h, isExactBookNum));
      }
    }

    if (matchedScores.length === matchedIds.length) {
      const idx = matchedIds.map((_, i) => i);
      idx.sort((a, b) => matchedScores[b] - matchedScores[a]);
      const urutIds = idx.map(i => matchedIds[i]);
      matchedIds.length = 0;
      for (const v of urutIds) matchedIds.push(v);
    }

    self.postMessage({
      type: 'SEARCH_RESULTS',
      searchId,
      resultIds: matchedIds,
      total: matchedIds.length
    });
  }
});
