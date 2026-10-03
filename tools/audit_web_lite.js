// tools/audit_web_lite.js
const fs = require('fs');
const path = require('path');

const htmlPath = path.join(__dirname, '..', 'index.html');
const html = fs.readFileSync(htmlPath, 'utf8');

console.log('=== AUDIT RINGAN WEB SAUNG HADIS (A11y, SEO, PWA, Best Practices) ===\n');

let issues = [];
let passed = [];

// 1. SEO AUDIT
console.log('--- 1. AUDIT SEO ---');
// Title
const titleMatch = html.match(/<title>([^<]+)<\/title>/i);
if (titleMatch && titleMatch[1].trim()) {
  passed.push(`Title tag: OK ("${titleMatch[1].trim()}")`);
} else {
  issues.push('SEO: Tag <title> tidak ditemukan atau kosong');
}

// Meta Description
const descMatch = html.match(/<meta\s+name=["']description["']\s+content=["']([^"']+)["']/i);
if (descMatch && descMatch[1].trim().length >= 30) {
  passed.push(`Meta Description: OK (${descMatch[1].length} karakter)`);
} else {
  issues.push('SEO: Meta description terlalu pendek atau tidak ada');
}

// Viewport
if (html.includes('name="viewport"')) {
  passed.push('Viewport Meta: OK');
} else {
  issues.push('SEO: Meta viewport tidak ditemukan');
}

// Canonical
if (html.includes('rel="canonical"')) {
  passed.push('Canonical Link: OK');
} else {
  issues.push('SEO: Canonical link tidak ditemukan');
}

// Schema.org Structured Data
if (html.includes('application/ld+json')) {
  passed.push('Schema.org JSON-LD: Terpasang');
} else {
  issues.push('SEO: Tidak ada data terstruktur Schema.org');
}

// 2. ACCESSIBILITY (A11Y) AUDIT
console.log('--- 2. AUDIT AKSESIBILITAS (A11Y) ---');
// Html lang
const langMatch = html.match(/<html[^>]+lang=["']([^"']+)["']/i);
if (langMatch) {
  passed.push(`HTML lang attribute: OK (${langMatch[1]})`);
} else {
  issues.push('A11y: Tag <html> tidak memiliki atribut lang');
}

// Images alt
const imgTags = html.match(/<img[^>]+>/gi) || [];
let imgsWithoutAlt = 0;
imgTags.forEach(img => {
  if (!/alt=["'][^"']*["']/i.test(img)) {
    imgsWithoutAlt++;
  }
});
if (imgsWithoutAlt === 0) {
  passed.push(`Image Alt attributes: Semua ${imgTags.length} gambar memiliki atribut alt`);
} else {
  issues.push(`A11y: Terdapat ${imgsWithoutAlt} tag <img> tanpa atribut alt`);
}

// Buttons without accessible text/aria-label
const btnTags = html.match(/<button[^>]*>[\s\S]*?<\/button>/gi) || [];
let emptyButtons = 0;
btnTags.forEach(btn => {
  const hasAria = /aria-label=["'][^"']+["']/i.test(btn) || /title=["'][^"']+["']/i.test(btn);
  const textContent = btn.replace(/<[^>]+>/g, '').trim();
  if (!hasAria && !textContent) {
    emptyButtons++;
  }
});
if (emptyButtons === 0) {
  passed.push(`Button Accessibility: Semua ${btnTags.length} tombol memiliki nama aksesibel (teks/aria-label/title)`);
} else {
  issues.push(`A11y: Terdapat ${emptyButtons} tombol tanpa nama aksesibel atau aria-label`);
}

// Inputs without label or placeholder/aria
const inputTags = html.match(/<input[^>]+>/gi) || [];
let unlabelledInputs = 0;
inputTags.forEach(inp => {
  if (/type=["'](hidden|submit|button)["']/i.test(inp)) return;
  const hasAria = /aria-label=["'][^"']+["']/i.test(inp) || /placeholder=["'][^"']+["']/i.test(inp) || /id=["'][^"']+["']/i.test(inp);
  if (!hasAria) unlabelledInputs++;
});
if (unlabelledInputs === 0) {
  passed.push(`Input Accessibility: Semua ${inputTags.length} input memiliki pengenal`);
} else {
  issues.push(`A11y: Terdapat ${unlabelledInputs} tag input tanpa placeholder/aria-label/id`);
}

// 3. PWA & BEST PRACTICES
console.log('--- 3. AUDIT PWA & BEST PRACTICES ---');
if (html.includes('manifest.json')) {
  passed.push('PWA Manifest link: OK');
} else {
  issues.push('PWA: Tidak ada link manifest.json');
}

if (html.includes('charset="UTF-8"')) {
  passed.push('Charset UTF-8: OK');
} else {
  issues.push('Best Practice: Tidak ada deklarasi charset UTF-8');
}

// Preconnect fonts
if (html.includes('rel="preconnect"')) {
  passed.push('Font Resource Hints (preconnect): Terpasang');
} else {
  issues.push('Performance: Belum ada rel="preconnect" untuk Google Fonts');
}

console.log('\n[HASIL AUDIT]');
console.log(`✅ Lulus: ${passed.length} kriteria`);
passed.forEach(p => console.log('   ✓ ' + p));

if (issues.length > 0) {
  console.log(`\n⚠️ Perlu Perbaikan: ${issues.length} catatan`);
  issues.forEach(i => console.log('   ✗ ' + i));
} else {
  console.log('\n🎉 Sempurna! Seluruh kriteria utama audit terpenuhi.');
}
