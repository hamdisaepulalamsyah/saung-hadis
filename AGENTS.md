# AGENTS.md — Saung Hadis

Proyek web **Saung Hadis**: pencarian, takhrij, dan visualisasi silsilah sanad hadis (PWA statis).
Lokasi: `D:\saung-hadis`

## Cara melanjutkan proyek ini (setelah restart Kilo)

1. Keluar sesi Kilo: `Ctrl+P` → **Exit**, atau ketik `/exit`.
2. Di terminal (PowerShell/CMD): `cd D:\saung-hadis`
3. Jalankan Kilo seperti biasa, mis. `kilo` atau `kilo .` (atau `kilo D:\saung-hadis` bila mendukung argumen folder).
4. Di sesi baru, bilang *"lanjutkan proyek Saung Hadis"* — arahkan ke `D:\saung-hadis`.

Catatan: skill `design-taste-frontend` (Taste Skill) dipasang di folder **global**
(`C:\Users\Administrator\.config\kilo\skills\design-taste-frontend\SKILL.md`), sehingga
tersedia di sesi apa pun setelah restart — tidak harus membuka tepat folder ini.
Bila lupa arahkan ke `D:\saung-hadis`, tetap aman karena file diakses lewat path absolut.

## Deploy

Jalankan `push.bat` (di folder proyek) → git add file terpilih, commit, lalu `git push origin main`.
Vercel auto-deploy dari GitHub (`hamdisaepulalamsyah-web/saung-hadis`). Tunggu 1–2 menit.
Setelah deploy, lakukan hard reload (`Ctrl+Shift+R`) karena PWA/service worker menyimpan shell di cache.

## Arsitektur singkat

- Statis: `index.html` + `index.css` + `app.js` (vanilla, tanpa framework).
- `sw.js`: service worker (cache v14) — network-first untuk app shell, cache font, cache-first untuk `/chunks/`.
  File raksasa (`hadis_db.json` 86 MB, `hadis_search_index.json` 29 MB) **sengaja tidak** di-cache SW; ditangani via IndexedDB.
- Data: `hadis_db.*`, `hadis_search_index.*`, dan `chunks/chunk_X.json|+.js` (detail sanad perawi).
- `manifest.json`: PWA (icon `icon_512.png`, start_url `./index.html`).

## Status fitur

- **Dihapus (cleanup):** Penyusun Sanad (composer), Syarah/HadeethEnc, fetch API Dorar, TTS.
- **Dipertahankan:** Gading API (`openHadithDynamic`, `fetch('https://api.hadith.gading.dev/...')`) — untuk browsing nomor hadis tertentu nanti; jangan dilepas.
- Halaman aktif: Beranda, Pencarian, Jelajah, Daftar Kajian, Tentang Kami.

## Skill desain (Taste Skill)

`design-taste-frontend` sudah terpasang global. Untuk memperbaiki tampilan, muat skill itu lalu
lakukan audit/redesign mengikuti aturannya (disiplin tipografi, larangan AI-purple/serif default,
eyebrow restraint, kontras CTA WCAG, dark-mode parity, pre-flight check). Skill berorientasi
React/Tailwind; prinsipnya tetap berlaku untuk situs vanilla ini. Skill saudara yang bisa dipasang:
`redesign-skill` (audit proyek existing), `minimalist-skill`, `soft-skill`, `brutalist-skill`.
