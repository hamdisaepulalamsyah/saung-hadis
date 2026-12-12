// ==========================================================================
// SAUNG HADIS · HIGH-PERFORMANCE BACKGROUND SEARCH WORKER (v186)
// Executes Arabic, Root Words & Indonesian FTS without blocking UI thread.
// ==========================================================================

let HADIS_STORE = [];
let FTS_STORE = null;

function normalizeArabic(text) {
  if (!text) return "";
  if (typeof text !== 'string') text = String(text);
  return text
    .trim()
    .replace(/[\u064B-\u065F\u0670\u0640]/g, "")
    .replace(/[أإآٱ]/g, "ا")
    .replace(/[ى]/g, "ي")
    .replace(/[ة]/g, "ه")
    .replace(/ء/g, "ا")
    .replace(/ئ/g, "ي")
    .replace(/ؤ/g, "و")
    .toLowerCase();
}

function extractArabicRoot(word) {
  let w = normalizeArabic(word).replace(/\s+/g, '');
  if (!w || w.length < 3) return w;
  if (w.length === 3) return w;

  // 1. Awalan Panjang
  if (w.startsWith('يست') || w.startsWith('تست') || w.startsWith('نست') || w.startsWith('است')) {
    w = w.slice(3);
  } else if (w.startsWith('وال') || w.startsWith('فال') || w.startsWith('كال') || w.startsWith('بال') || w.startsWith('ولل')) {
    w = w.slice(3);
  } else if (w.startsWith('ال') || w.startsWith('لل')) {
    w = w.slice(2);
  }

  // 2. Akhiran Jamak / Dhomir
  w = w.replace(/(هما|كما|تمو|تين|تان|يين)$/, '');
  w = w.replace(/(هم|هن|كم|كن|ها|نا|ات|ون|ين|ان|وا)$/, '');
  w = w.replace(/(ت|ه|ي|ك)$/, (m) => (w.length > 3 ? '' : m));

  if (w.length === 3) return w;

  // 3. Awalan Fi'il Mudhari' / Isim (ي, ت, ن, ا, م, س)
  if (w.length >= 4 && /^[يتنامس]/.test(w)) {
    if (w.startsWith('م') && w.length === 5 && w[3] === 'و') {
      return w[1] + w[2] + w[4];
    }
    if (w.startsWith('م') && w[1] === 'ت' && w.length === 5) {
      return w[2] + w[3] + w[4];
    }
    if (w.startsWith('م') && w.length === 4) {
      return w.slice(1);
    }
    w = w.slice(1);
  }

  if (w.length === 3) return w;

  // 4. Pola Sisipan Wazan
  if (w[1] === 'ا' && w.length === 4) return w[0] + w.slice(2); // fa'il (katib -> ktb)
  if (w[2] === 'ا' && w.length === 4) return w.slice(0, 2) + w[3]; // fa'al (kitab -> ktb)
  if (w[2] === 'ي' && w.length === 4) return w.slice(0, 2) + w[3]; // fa'il (rahim -> rhm)
  if (w[2] === 'و' && w.length === 4) return w.slice(0, 2) + w[3]; // fa'ul (ghafur -> ghfr)

  if (w.length > 3 && w.includes('ا')) w = w.replace('ا', '');
  if (w.length > 3 && w.includes('ي')) w = w.replace('ي', '');

  return w.length >= 3 ? w.slice(0, 3) : w;
}

function buildArabicRootMatcher(query) {
  if (!query) return null;
  // Deteksi jika diawali perintah eksplisit akar kata
  let cleanQ = query.trim();
  const explicitMatch = cleanQ.match(/^(?:akar|root|jadzr|جذر)\s*[:=]?\s*(.+)$/i);
  if (explicitMatch) cleanQ = explicitMatch[1].trim();

  const norm = normalizeArabic(cleanQ);
  if (!norm || norm.length < 2) return null;

  // Abaikan jika berupa frasa panjang > 1 kata kecuali jika eksplisit
  const words = norm.split(/\s+/);
  if (words.length > 1 && !explicitMatch) return null;
  const targetWord = words[0];

  const root = extractArabicRoot(targetWord);
  if (!root || root.length < 2 || root.length > 4) return null;

  let r1 = root[0], r2 = root[1], r3 = root[2] || root[1];
  const stems = [];

  // 1. Mudha'af / Geminate (e.g. حج, حب, رد)
  if (root.length === 2 || r2 === r3) {
    const d = r1;
    const r = r2;
    stems.push(d + r);
    stems.push(d + r + r);
    stems.push('[يتنا]' + d + r);
    stems.push('[يتنا]' + d + r + r);
    stems.push(d + 'ا' + r);
    stems.push('م' + d + r + 'و' + r);
    stems.push('م' + d + r);
    stems.push('ا?' + d + 'ت' + r);
  }
  // 2. Ajwaf / Hollow (e.g. صوم, توب, قول, بيع)
  else if (r2 === 'و' || r2 === 'ي' || r2 === 'ا') {
    stems.push(r1 + 'ا' + r3);
    stems.push(r1 + r3 + '(?:ت|نا|تم)');
    stems.push('[يتنا]' + r1 + '[وي]' + r3);
    stems.push('[يتنا]' + r1 + 'ا' + r3);
    stems.push(r1 + '[وي]' + r3);
    stems.push(r1 + '[وي]ا' + r3);
    stems.push(r1 + 'ا[ءي]' + r3);
    stems.push('م' + r1 + '[وي]' + r3);
    stems.push('(?:است|[يتنا]ست)' + r1 + 'ا?' + r3);
  }
  // 3. Naqis / Defective (e.g. دعو, هدي, صلو)
  else if (r3 === 'و' || r3 === 'ي' || r3 === 'ا' || r3 === 'ى') {
    stems.push(r1 + r2 + '[اوي]');
    stems.push('[يتنا]' + r1 + r2 + '[اوي]?');
    stems.push(r1 + 'ا' + r2 + '[ي]?');
    stems.push(r1 + r2 + 'و[هة]');
    stems.push(r1 + r2 + 'ا[هة]');
  }
  // 4. Salim / Regular Sound (e.g. كتب, رحم, نصح, علم, صدق, صبر)
  else {
    stems.push(r1 + r2 + r3);
    stems.push(r1 + r2 + r3 + '(?:ت|وا|نا|تم)');
    stems.push('[يتنا]' + r1 + r2 + r3);
    stems.push('ا' + r1 + r2 + r3);
    stems.push(r1 + 'ا' + r2 + r3);
    stems.push('م' + r1 + r2 + 'و' + r3);
    stems.push(r1 + r2 + 'ا' + r3);
    stems.push(r1 + r2 + 'ي' + r3);
    stems.push(r1 + r2 + 'و' + r3);
    stems.push('ت' + r1 + r2 + 'ي' + r3);
    stems.push('(?:است|[يتنا]ست)' + r1 + r2 + r3);
    stems.push('(?:ت|[يتنا]ت)' + r1 + 'ا?' + r2 + r3);
    stems.push('(?:ا|[يتنا])' + r1 + 'ت' + r2 + r3);
  }

  const prefix = '(?:[وفبلك]|ال|لل|كال|فال|وال|بال)?';
  const suffix = '(?:ان|ين|ون|ات|تم|وا|نا|ها|هم|هن|كم|كن|ه|ي|ك|ة)?';
  const pattern = new RegExp('(?:^|[\\s،.؟!:;])' + prefix + '(?:' + stems.join('|') + ')' + suffix + '(?=[\\s،.؟!:;]|$)', 'i');

  return {
    root: root,
    displayRoot: [r1, r2, r3].join(' - '),
    regex: pattern,
    isExplicit: !!explicitMatch
  };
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
       .replace(/\bramadhan\b/g, 'ramadan')
       .replace(/\bwudu\b/g, 'wudhu')
       .replace(/\bzikir\b/g, 'dzikir')
       .replace(/\bhadits\b/g, 'hadis')
       .replace(/\bsunah\b/g, 'sunnah')
       .replace(/\bjumat\b|\bjum'at\b|\bjumaat\b/g, 'jumat');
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
  if (!status || typeof status !== 'string') return 'perlu_verifikasi';
  const norm = status.toLowerCase()
    .normalize('NFD').replace(/[\u0300-\u036f]/g, '')
    .replace(/['’‘ʿʾ`]/g, '')
    .replace(/[-_]/g, ' ')
    .trim();
  if (norm === 'sahih atau hasan' || norm === 'sahih / hasan') return 'sahih_atau_hasan';
  if (norm.includes('hasan') && (norm.includes('shahih') || norm.includes('sahih'))) return 'hasan_sahih';
  if (norm.includes('maudhu') || norm.includes('maudu') || norm.includes('mawdu') || norm.includes('palsu') || norm.includes('fabricated')) return 'maudu';
  if (norm.includes('munkar')) return 'munkar';
  if (norm.includes('dhaif') || norm.includes('daif') || norm.includes('lemah') || norm.includes('jiddan') || norm.includes('syadz') || norm.includes('shadh') || norm.includes('matruk') || norm.includes('weak')) return 'dhaif';
  if (norm.includes('shahih') || norm.includes('sahih')) return 'sahih';
  if (norm.includes('hasan')) return 'hasan';
  return 'perlu_verifikasi';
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

function hitungSkorRelevansi(h, isExactBookNum, isRootMatch) {
  var s = 0;
  if (isExactBookNum) {
    s += 50000;
  }
  if (isRootMatch) {
    s += 800;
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
    const { query, filter, searchId, rootOnly } = data;
    if (!query) {
      self.postMessage({ type: 'SEARCH_RESULTS', searchId, resultIds: [], total: 0, rootInfo: null });
      return;
    }

    const normQ = normalizeArabic(query);
    const normQSpaced = normQ
      ? normQ
          .replace(/(عبد)(الله|الرحمن|الرحيم|العزيز|الملك|الكريم|الجبار|الوهاب|الرزاق|العليم|الحكيم|القادر|الغفور|المجيد|السميع|البصير|اللطيف|الخبير|الحليم|العظيم|العلي|الكبير|الحفيظ|الوكيل|القوي|المتين|الولي|الحميد|الواحد|الصمد)/g, '$1 $2')
          .replace(/(رسول)(الله)/g, '$1 $2')
          .replace(/(صلي)(الله)/g, '$1 $2')
      : '';
    const normIdQ = normalizeIndonesian(query);
    const hasArabic = /[\u0600-\u06FF]/.test(query);
    const hasIndonesian = !hasArabic || /[a-zA-Z0-9]/.test(query);
    const activeFilter = filter || 'all';
    const bookNumQuery = parseBookNumberQuery(query);
    const rootMatcher = buildArabicRootMatcher(query);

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
      let isRootMatch = false;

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

      // 2. Pencocokan teks Arab langsung (termasuk variasi spasi kata majemuk seperti عبدالله)
      if (!matchQ && hasArabic && normQ) {
        const arCandidates = (normQSpaced && normQSpaced !== normQ) ? [normQ, normQSpaced] : [normQ];
        const arField = h._normArabic || (h.arabic ? normalizeArabic(h.arabic) : '') || (FTS_STORE && FTS_STORE[h.id] && FTS_STORE[h.id][0] ? FTS_STORE[h.id][0] : '');
        if (arField) {
          for (let ci = 0; ci < arCandidates.length; ci++) {
            if (arField.includes(arCandidates[ci])) {
              matchQ = true;
              break;
            }
          }
        }
      }

      // 2b. Pencocokan Akar Kata Arab (Tasyrif / Root Words Matcher)
      if (!matchQ && rootMatcher) {
        const arText = h._normArabic || (h.arabic ? normalizeArabic(h.arabic) : '') || (FTS_STORE && FTS_STORE[h.id] && FTS_STORE[h.id][0] ? FTS_STORE[h.id][0] : '');
        if (arText && rootMatcher.regex.test(arText)) {
          matchQ = true;
          isRootMatch = true;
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
            matchF = (normStatus === 'sahih' || normStatus === 'hasan_sahih' || normStatus === 'sahih_atau_hasan');
          } else if (activeFilter === 'hasan') {
            matchF = (normStatus === 'hasan' || normStatus === 'hasan_sahih' || normStatus === 'sahih_atau_hasan');
          } else if (activeFilter === 'dhaif') {
            matchF = (normStatus === 'dhaif' || normStatus === 'munkar');
          } else if (activeFilter === 'maudu') {
            matchF = (normStatus === 'maudu');
          }
          if (!matchF) continue;
        }
        matchedIds.push(h.id);
        matchedScores.push(hitungSkorRelevansi(h, isExactBookNum, isRootMatch));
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
      total: matchedIds.length,
      rootInfo: rootMatcher ? {
        root: rootMatcher.root,
        displayRoot: rootMatcher.displayRoot,
        isExplicit: rootMatcher.isExplicit
      } : null
    });
  }
});
