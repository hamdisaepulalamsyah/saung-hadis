#!/usr/bin/env node
/**
 * tools/generate_sitemap.js — Pembuat sitemap.xml Saung Hadis.
 *
 * Tujuan: menghasilkan sitemap yang VALID & informatif untuk mesin pencari + crawler AI.
 *  - lastmod: tanggal perubahan konten (dari mtime data/saung_master.db, fallback hari ini).
 *  - Hanya memasukkan hadis yang benar-benar ada (dibaca dari chunks/chunk_*.json).
 *  - URL perawi TIDAK dimasukkan di sini karena 26.002 perawi akan melewati batas
 *    50.000 URL/berkas. Itu perlu sitemap-index terpisah (lihat catatan di bawah).
 *
 * Catatan: skrip ini READ-ONLY terhadap DB; tidak menulis apa pun selain sitemap.xml.
 *
 * Pemakaian: node tools/generate_sitemap.js
 */
const fs = require('fs');
const path = require('path');

const ROOT = path.join(__dirname, '..');
const BASE = 'https://saunghadis.web.id';

const KITAB = ['bukhari', 'muslim', 'tirmidhi', 'abi_dawud', 'an_nasai', 'ibn_majah', 'darimi', 'ahmad', 'malik'];

function lastmodDariDb() {
  try {
    const st = fs.statSync(path.join(ROOT, 'data', 'saung_master.db'));
    return st.mtime.toISOString().slice(0, 10);
  } catch (e) {
    return new Date().toISOString().slice(0, 10);
  }
}

function daftarIdHadis() {
  const dir = path.join(ROOT, 'chunks');
  const ids = [];
  if (!fs.existsSync(dir)) return ids;
  const files = fs.readdirSync(dir).filter(f => /^chunk_\d+\.json$/.test(f))
    .sort((a, b) => parseInt(a.match(/\d+/)[0], 10) - parseInt(b.match(/\d+/)[0], 10));
  for (const f of files) {
    try {
      const arr = JSON.parse(fs.readFileSync(path.join(dir, f), 'utf8'));
      if (Array.isArray(arr)) for (const h of arr) if (h && h.id != null) ids.push(h.id);
    } catch (e) {
      console.warn('lewati (gagal parse):', f, e.message);
    }
  }
  return ids;
}

function main() {
  const lastmod = lastmodDariDb();
  const ids = daftarIdHadis();
  const baris = [];
  baris.push('<?xml version="1.0" encoding="UTF-8"?>');
  baris.push('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">');
  const add = (loc, prio, freq) =>
    baris.push(`  <url><loc>${BASE}${loc}</loc><lastmod>${lastmod}</lastmod><changefreq>${freq}</changefreq><priority>${prio}</priority></url>`);

  add('/', '1.0', 'daily');
  for (const k of KITAB) add(`/kitab/${k}`, '0.8', 'weekly');
  for (const id of ids) add(`/hadis/${id}`, '0.6', 'monthly');

  baris.push('</urlset>');
  fs.writeFileSync(path.join(ROOT, 'sitemap.xml'), baris.join('\n') + '\n', 'utf8');
  console.log(`sitemap.xml ditulis: ${ids.length} hadis + ${KITAB.length} kitab + 1 beranda = ${ids.length + KITAB.length + 1} URL (lastmod=${lastmod})`);
}

main();
