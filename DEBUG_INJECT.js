// SAUNG HADIS DEBUG CONSOLE SCRIPT
// Paste ini di browser console (F12 > Console) lalu tekan Enter
// Script ini akan test semua fitur dan lapor hasilnya

(function() {
  const results = [];
  const log = (label, ok, detail) => {
    results.push({label, ok, detail});
    console.log(ok ? '✅' : '❌', label, detail || '');
  };

  // 1. Cek data loaded
  log('HADIS_DB loaded', typeof HADIS_DB !== 'undefined' && HADIS_DB.length > 0, 'count=' + (HADIS_DB ? HADIS_DB.length : 0));
  log('GROUPED_BOOKS loaded', typeof GROUPED_BOOKS !== 'undefined' && Object.keys(GROUPED_BOOKS).length > 0, 'books=' + (GROUPED_BOOKS ? Object.keys(GROUPED_BOOKS).length : 0));
  log('SOURCE_LOOKUP loaded', typeof SOURCE_LOOKUP !== 'undefined' && Object.keys(SOURCE_LOOKUP).length > 0, 'entries=' + (SOURCE_LOOKUP ? Object.keys(SOURCE_LOOKUP).length : 0));
  log('HADIS_ID_MAP loaded', typeof HADIS_ID_MAP !== 'undefined' && Object.keys(HADIS_ID_MAP).length > 0, 'entries=' + (HADIS_ID_MAP ? Object.keys(HADIS_ID_MAP).length : 0));
  log('PARALLEL_INDEX loaded', typeof PARALLEL_INDEX !== 'undefined' && PARALLEL_INDEX !== null, 'entries=' + (PARALLEL_INDEX ? Object.keys(PARALLEL_INDEX).length : 0));
  log('isDatabaseLoaded', typeof isDatabaseLoaded !== 'undefined' && isDatabaseLoaded === true, '');

  // 2. Cek functions exist
  log('buildCardDetailContent exists', typeof buildCardDetailContent === 'function', '');
  log('ensureHadithDetails exists', typeof ensureHadithDetails === 'function', '');
  log('switchTab exists', typeof switchTab === 'function', '');
  log('findParallelRiwayat exists', typeof findParallelRiwayat === 'function', '');
  log('toggleCard exists', typeof toggleCard === 'function', '');
  log('openHadithFromJelajah exists', typeof openHadithFromJelajah === 'function', '');

  // 3. Cek CSS tab visibility
  const testPanel = document.createElement('div');
  testPanel.className = 'tab-panel';
  document.body.appendChild(testPanel);
  const baseDisplay = getComputedStyle(testPanel).display;
  testPanel.classList.add('active');
  const activeDisplay = getComputedStyle(testPanel).display;
  document.body.removeChild(testPanel);
  log('CSS .tab-panel = none', baseDisplay === 'none', 'got: ' + baseDisplay);
  log('CSS .tab-panel.active = block', activeDisplay === 'block' || activeDisplay === 'flex', 'got: ' + activeDisplay);

  // 4. Test render one hadith with full data
  if (typeof HADIS_DB !== 'undefined' && HADIS_DB.length > 0 && typeof buildCardDetailContent === 'function') {
    const h = HADIS_DB[0];
    // Simulate chunk data (copy fields from chunk_0 if available)
    if (h.sanad && h.sanad.length > 0) {
      const html = buildCardDetailContent(h, '');
      log('buildCardDetailContent renders', html.length > 100, 'length=' + html.length);
      log('Tab: Matan', html.includes('tab-panel-matan'), '');
      log('Tab: Sanad', html.includes('tab-panel-sanad'), '');
      log('Tab: Hukum', html.includes('tab-panel-hukum'), '');
      log('Tab: Mukhrij', html.includes('tab-panel-mukhrij'), '');
      log('Tab: Takhrij/Parallel', html.includes('tab-panel-takhrij'), '');

      // Check hukum content
      const hukumIdx = html.indexOf('tab-panel-hukum');
      const mukhIdx = html.indexOf('tab-panel-mukhrij', hukumIdx);
      const hukumSection = html.substring(hukumIdx, mukhIdx);
      log('Hukum has content', hukumSection.includes('Status Hukum') && !hukumSection.includes('belum tersedia'), 'len=' + hukumSection.length);

      // Check mukhrij content
      const takhIdx = html.indexOf('tab-panel-takhrij', mukhIdx);
      const mukhSection = html.substring(mukhIdx, takhIdx);
      log('Mukhrij has content', mukhSection.includes('Katalog Mukhrij'), 'len=' + mukhSection.length);

      // Check parallel
      const parallelSection = html.substring(takhIdx, Math.min(takhIdx + 500, html.length));
      log('Parallel has content', parallelSection.includes('Syāhid') || parallelSection.includes('Mutāba') || parallelSection.includes('Tidak ditemukan'), '');
    } else {
      log('HADIS_DB[0] chunk data', false, 'sanad=' + (h.sanad ? h.sanad.length : 0) + ' ulama=' + (h.ulama ? h.ulama.length : 0) + ' mukhrij=' + (h.mukhrij ? h.mukhrij.length : 0));
    }
  }

  // 5. Check for existing card-detail elements
  const cardDetails = document.querySelectorAll('.card-detail');
  log('Card-detail elements in DOM', cardDetails.length > 0, 'count=' + cardDetails.length);
  const openPanels = document.querySelectorAll('.tab-panel.active');
  log('Active tab panels in DOM', openPanels.length > 0, 'count=' + openPanels.length);

  // 6. Check service worker version
  const sw = document.querySelector('script[src*="sw.js"]');
  log('Service Worker registered', navigator.serviceWorker ? 'yes' : 'no', '');

  // Print summary
  const passed = results.filter(r => r.ok).length;
  const failed = results.filter(r => !r.ok).length;
  console.log('');
  console.log('==========================================');
  console.log('SAUNG HADIS DEBUG: ' + passed + ' passed, ' + failed + ' failed');
  console.log('==========================================');
  results.filter(r => !r.ok).forEach(r => console.log('❌ FAIL:', r.label, r.detail));
})();
