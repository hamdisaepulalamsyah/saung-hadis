#!/usr/bin/env node
/**
 * tools/mobile_view.js
 * Mobile Viewport Inspector & UI/UX Auditor untuk Saung Hadis
 * 
 * Penggunaan via CLI:
 *   node tools/mobile_view.js [opsi]
 * 
 * Opsi:
 *   --local            Gunakan web lokal (default, super cepat, offline & ramah resource)
 *   --url <url>        Target remote URL (mis. https://www.saunghadis.com/)
 *   --page <page>      Halaman target ('home', 'cari', 'jelajah', 'perawi', 'metodologi', 'hadis-1')
 *   --device <device>  'iphone' (390x844), 'android' (360x800), 'tablet' (768x1024)
 *   --click <selector> Klik elemen sebelum tangkap layar (mis. '.rawi-card', '#rawi-tab-jarh')
 *   --output <path>    Path file gambar output
 *   --audit            Jalankan automated UI/UX audit (overflow, tap-target, readability)
 */

const puppeteer = require('puppeteer');
const path = require('path');
const fs = require('fs');
const http = require('http');
const os = require('os');

const DEVICE_VIEWPORTS = {
  iphone: { width: 390, height: 844, isMobile: true, hasTouch: true, deviceScaleFactor: 2 },
  android: { width: 360, height: 800, isMobile: true, hasTouch: true, deviceScaleFactor: 2 },
  tablet: { width: 768, height: 1024, isMobile: true, hasTouch: true, deviceScaleFactor: 2 }
};

const MIME_TYPES = {
  '.html': 'text/html; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.js': 'application/javascript; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.svg': 'image/svg+xml',
  '.ico': 'image/x-icon',
  '.woff2': 'font/woff2',
  '.woff': 'font/woff'
};

function startLocalServer(rootDir) {
  return new Promise((resolve) => {
    const server = http.createServer((req, res) => {
      let reqPath = decodeURI(req.url.split('?')[0]);
      if (reqPath === '/' || reqPath === '') reqPath = '/index.html';
      const filePath = path.join(rootDir, reqPath);
      const ext = path.extname(filePath).toLowerCase();

      fs.readFile(filePath, (err, data) => {
        if (err) {
          res.writeHead(404, { 'Content-Type': 'text/plain' });
          res.end('404 Not Found');
          return;
        }
        res.writeHead(200, {
          'Content-Type': MIME_TYPES[ext] || 'application/octet-stream',
          'Access-Control-Allow-Origin': '*'
        });
        res.end(data);
      });
    });

    server.listen(0, '127.0.0.1', () => {
      const port = server.address().port;
      resolve({ server, url: `http://127.0.0.1:${port}/` });
    });
  });
}

function getBrowserExecutablePath() {
  const possiblePaths = [
    'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe',
    'C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe',
    'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
    'C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe',
    (process.env.LOCALAPPDATA || '') + '\\Google\\Chrome\\Application\\chrome.exe'
  ];
  for (const p of possiblePaths) {
    if (fs.existsSync(p)) return p;
  }
  return null;
}

function parseArgs() {
  const args = process.argv.slice(2);
  const options = {
    local: true,
    url: null,
    page: 'home',
    device: 'iphone',
    click: null,
    output: null,
    audit: false,
    delay: 1500
  };

  for (let i = 0; i < args.length; i++) {
    let arg = args[i];
    let val = null;
    if (arg.includes('=')) {
      const parts = arg.split('=');
      arg = parts[0];
      val = parts.slice(1).join('=');
    }
    if (arg === '--url') {
      options.url = val || args[++i];
      options.local = false;
    } else if (arg === '--local') {
      options.local = true;
    } else if (arg === '--page') {
      options.page = val || args[++i];
    } else if (arg === '--device') {
      options.device = val || args[++i];
    } else if (arg === '--click') {
      options.click = val || args[++i];
    } else if (arg === '--output') {
      options.output = val || args[++i];
    } else if (arg === '--audit') {
      options.audit = true;
    } else if (arg === '--delay') {
      options.delay = parseInt(val || args[++i], 10);
    }
  }

  return options;
}

async function runMobileAudit() {
  const opts = parseArgs();
  const vp = DEVICE_VIEWPORTS[opts.device] || DEVICE_VIEWPORTS.iphone;

  // Path penyimpanan screenshot
  let outPath = opts.output;
  if (!outPath) {
    const brainDir = path.resolve('C:/Users/Pyxis/.gemini/antigravity/brain/415c8ced-e04a-4853-b401-34c3c920cf35/mobile_views');
    if (!fs.existsSync(brainDir)) fs.mkdirSync(brainDir, { recursive: true });
    const timestamp = Date.now();
    outPath = path.join(brainDir, `mobile_${opts.page}_${opts.device}_${timestamp}.png`);
  } else {
    outPath = path.resolve(outPath);
    const parentDir = path.dirname(outPath);
    if (!fs.existsSync(parentDir)) fs.mkdirSync(parentDir, { recursive: true });
  }

  let serverInfo = null;
  let browser = null;
  let tempUserDataDir = null;

  try {
    let baseUrl = opts.url;
    if (opts.local || !baseUrl) {
      console.log('[MobileView] Menjalankan lightweight local static server...');
      serverInfo = await startLocalServer(process.cwd());
      baseUrl = serverInfo.url;
      console.log(`[MobileView] Server lokal aktif di: ${baseUrl}`);
    }

    const execPath = getBrowserExecutablePath();
    tempUserDataDir = path.join(os.tmpdir(), `saung_pup_${Date.now()}_${Math.random().toString(36).slice(2, 6)}`);
    console.log(`[MobileView] Membuka browser Chromium (${opts.device} ${vp.width}x${vp.height})...`);
    browser = await puppeteer.launch({
      headless: 'new',
      executablePath: execPath || undefined,
      userDataDir: tempUserDataDir,
      args: [
        '--no-sandbox',
        '--disable-setuid-sandbox',
        '--disable-gpu',
        '--disable-dev-shm-usage',
        '--disable-software-rasterizer',
        '--disable-extensions',
        '--disable-background-networking',
        '--disable-default-apps',
        '--disable-sync',
        '--disable-translate',
        '--mute-audio',
        '--no-first-run',
        '--js-flags=--max-old-space-size=256'
      ]
    });

    const page = await browser.newPage();
    await page.setViewport(vp);

    let targetUrl = baseUrl;
    if (opts.page === 'hadis-1') targetUrl += '?hadis=1';
    else if (opts.page === 'cari') targetUrl += '?q=niat';
    else if (opts.page === 'jelajah') targetUrl += '?kitab=bukhari';
    else if (opts.page === 'perawi') targetUrl += '?perawi=1';
    else if (opts.page === 'maktabah' || opts.page === 'perpustakaan') targetUrl += '?tab=perpustakaan';

    console.log(`[MobileView] Membuka: ${targetUrl}`);
    await page.goto(targetUrl, { waitUntil: 'domcontentloaded', timeout: 40000 });

    // Pastikan halaman target aktif via SPA handler
    await page.evaluate((pg) => {
      try {
        if (pg === 'cari') showPage('cari');
        else if (pg === 'jelajah') { showPage('jelajah'); if (typeof selectBook === 'function') selectBook('Ṣaḥīḥ al-Bukhārī'); }
        else if (pg === 'perawi') showPage('perawi');
        else if (pg === 'maktabah' || pg === 'perpustakaan') showPage('perpustakaan');
        else if (pg === 'kajian' || pg === 'favorit') showPage('favorit');
        else if (pg === 'hadis-1') { showPage('cari'); if (typeof openHadithFromJelajah === 'function') openHadithFromJelajah('1', true); }
      } catch (e) {
        console.warn('SPA page eval warning:', e.message);
      }
    }, opts.page);

    if (opts.delay > 0) {
      await new Promise(r => setTimeout(r, opts.delay));
    }

    // Aksi klik interaktif bila ada
    if (opts.click) {
      console.log(`[MobileView] Mengklik elemen: ${opts.click}`);
      await page.waitForSelector(opts.click, { timeout: 6000 }).catch(() => null);
      await page.click(opts.click).catch(e => console.warn(`[MobileView] Gagal klik:`, e.message));
      await new Promise(r => setTimeout(r, 1000));
    }

    // Tangkap screenshot
    await page.screenshot({ path: outPath, fullPage: false });
    console.log(`[MobileView] ✔ Screenshot viewport berhasil disimpan ke:\n  -> ${outPath}`);

    // Audit UI & UX Mobile
    console.log('\n======================================================');
    console.log('   HASIL AUDIT UI & UX MOBILE (SAUNG HADIS)           ');
    console.log('======================================================');

    const auditResults = await page.evaluate((vpWidth) => {
      const issues = [];
      const stats = {};

      // 1. Cek Horizontal Overflow
      const docWidth = document.documentElement.scrollWidth;
      const bodyWidth = document.body.scrollWidth;
      const winWidth = window.innerWidth;
      const maxScroll = Math.max(docWidth, bodyWidth);

      stats.viewportWidth = winWidth;
      stats.pageScrollWidth = maxScroll;
      stats.hasHorizontalOverflow = maxScroll > winWidth + 2;

      if (stats.hasHorizontalOverflow) {
        const leakingElements = [];
        document.querySelectorAll('*').forEach(el => {
          const rect = el.getBoundingClientRect();
          if (rect.right > winWidth + 5) {
            leakingElements.push({
              tag: el.tagName.toLowerCase(),
              cls: (el.className || '').toString().slice(0, 50),
              id: el.id || '',
              right: Math.round(rect.right),
              overflowPx: Math.round(rect.right - winWidth)
            });
          }
        });
        issues.push({
          type: 'HORIZONTAL_OVERFLOW',
          severity: 'HIGH',
          desc: `Terdapat kebocoran layout horizontal (${maxScroll}px > viewport ${winWidth}px)`,
          samples: leakingElements.slice(0, 5)
        });
      }

      // 2. Cek Tap Target Sizes
      const tapTargets = document.querySelectorAll('button, a, input, select, .orb, .chip, .rawi-card, .rawi-tab-btn');
      let smallTargets = 0;
      const smallSamples = [];
      tapTargets.forEach(el => {
        const rect = el.getBoundingClientRect();
        if (rect.width > 0 && rect.height > 0 && rect.top < window.innerHeight && rect.bottom > 0) {
          if (rect.width < 36 || rect.height < 36) {
            smallTargets++;
            if (smallSamples.length < 5) {
              smallSamples.push({
                text: (el.innerText || el.getAttribute('aria-label') || el.tagName).trim().slice(0, 30),
                width: Math.round(rect.width),
                height: Math.round(rect.height)
              });
            }
          }
        }
      });
      stats.visibleInteractiveElements = tapTargets.length;
      stats.smallTapTargets = smallTargets;
      if (smallTargets > 0) {
        issues.push({
          type: 'SMALL_TAP_TARGETS',
          severity: 'MEDIUM',
          desc: `Ditemukan ${smallTargets} elemen interaktif berukuran < 36px (standar aksesibilitas mobile: min 44x44px atau min 38px dengan padding).`,
          samples: smallSamples
        });
      }

      // 3. Cek Font Legibility (< 11px)
      let tinyTextCount = 0;
      const textSamples = [];
      document.querySelectorAll('p, span, div, a, li').forEach(el => {
        if (el.children.length === 0 && (el.innerText || '').trim().length > 2) {
          const fontSize = parseFloat(window.getComputedStyle(el).fontSize);
          if (fontSize < 11) {
            tinyTextCount++;
            if (textSamples.length < 5) {
              textSamples.push({
                text: el.innerText.trim().slice(0, 30),
                size: fontSize + 'px'
              });
            }
          }
        }
      });
      stats.tinyTextCount = tinyTextCount;
      if (tinyTextCount > 0) {
        issues.push({
          type: 'TINY_TEXT',
          severity: 'LOW',
          desc: `Ditemukan ${tinyTextCount} elemen teks dengan ukuran font < 11px yang mungkin sulit dibaca di layar HP.`,
          samples: textSamples
        });
      }

      // 4. Cek Universal Bottom Sheet & Mobile Bottom Nav
      const mobileNav = document.querySelector('.mobile-bottom-nav');
      stats.mobileNavPresent = !!mobileNav;
      stats.mobileNavVisible = mobileNav ? window.getComputedStyle(mobileNav).display !== 'none' : false;

      const bottomSheet = document.getElementById('universal-bottom-sheet');
      stats.bottomSheetPresent = !!bottomSheet;

      return { stats, issues };
    }, vp.width);

    console.log(`Viewport: ${auditResults.stats.viewportWidth}px | Scroll Width: ${auditResults.stats.pageScrollWidth}px`);
    console.log(`Horizontal Overflow: ${auditResults.stats.hasHorizontalOverflow ? '❌ TERDETEKSI BOCOR' : '✔ AMAN (Tidak Bocor)'}`);
    console.log(`Mobile Bottom Nav: ${auditResults.stats.mobileNavVisible ? '✔ Aktif & Terlihat' : '⚠ Tidak terlihat'}`);
    console.log(`Elemen Interaktif Terpantau: ${auditResults.stats.visibleInteractiveElements}`);

    if (auditResults.issues.length === 0) {
      console.log('\n✔ HASIL AUDIT: SEMPURNA! Tidak ada isu layout mobile yang terdeteksi.');
    } else {
      console.log(`\n⚠ DITEMUKAN ${auditResults.issues.length} CATATAN AUDIT:`);
      auditResults.issues.forEach((iss, idx) => {
        console.log(`\n[${idx + 1}] [${iss.severity}] ${iss.type}: ${iss.desc}`);
        if (iss.samples && iss.samples.length > 0) {
          console.log('    Sampel elemen:', JSON.stringify(iss.samples, null, 2));
        }
      });
    }

    console.log('======================================================\n');
    return { outPath, auditResults };

  } catch (err) {
    console.error('[MobileView Error]:', err);
    throw err;
  } finally {
    if (browser) {
      await browser.close();
      console.log('[MobileView] Browser ditutup bersih.');
    }
    if (tempUserDataDir && fs.existsSync(tempUserDataDir)) {
      try { fs.rmSync(tempUserDataDir, { recursive: true, force: true }); } catch (e) {}
    }
    if (serverInfo && serverInfo.server) {
      serverInfo.server.close();
      console.log('[MobileView] Server lokal dimatikan.');
    }
  }
}

if (require.main === module) {
  runMobileAudit().catch(() => process.exit(1));
}

module.exports = { runMobileAudit };
