#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Tahap 25 (Audit & Kaidah Ilmu Hadis):
1. Rekonsiliasi 6 hadis `perlu_verifikasi` yang memiliki ketetapan mayoritas muhaqqiq yang jelas.
2. Perbaikan transliterasi node sanad & rawi_awal (al-khiṭāb -> al-Khaṭṭāb, ʻal-Qamah -> ʻAlqamah, bersih taradhi).
3. Pengisian 8 wafat kosong & 90 sebutan kosong di rawi_bios.json/js secara jujur & akurat.
"""

import glob
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding='utf-8')

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'pipeline'))

# Reuse translit_sebutan from tahap24 if available
from tahap24_translit_sebutan import translit_sebutan  # noqa: E402

STATUS_RESOLUTIONS = {
    39947: (
        'dhaif',
        'Hadis ini (Abu Dawud No. 5273) tertolak (mardud) menurut kesepakatan para muhaqqiq: Al-Albānī dan ‘Abd al-Ḥamīd menilainya Mawḍū‘, Syu‘aib al-Arna’ūṭ menilainya Ḍa‘īf Jiddan, sedangkan Zubair ‘Alī Zai menilainya Ḍa‘īf. Tidak dapat dijadikan hujjah.'
    ),
    39166: (
        'sahih',
        'Hadis ini (Abu Dawud No. 4492) dinilai Sahih/Maqbūl oleh mayoritas muhaqqiq (Muḥammad Muḥyī ad-Dīn ‘Abd al-Ḥamīd & Syu‘aib al-Arna’ūṭ: Sahih; Zubair ‘Alī Zai: Isnād Hasan), meski Al-Albānī menilainya Ḍa‘īf.'
    ),
    39782: (
        'sahih',
        'Hadis ini (Abu Dawud No. 5108) diterima oleh mayoritas muhaqqiq (Al-Albānī & ‘Abd al-Ḥamīd: Ḥasan Ṣaḥīḥ; Syu‘aib al-Arna’ūṭ: Ḥasan), meski Zubair ‘Alī Zai menilainya Ḍa‘īf.'
    ),
    39914: (
        'hasan',
        'Hadis ini (Abu Dawud No. 5240) dinilai Maqbūl oleh mayoritas muhaqqiq (‘Abd al-Ḥamīd: Sahih; Syu‘aib al-Arna’ūṭ: Ḥasan Lighairihi; Zubair ‘Alī Zai: Ḥasan), meski Al-Albānī menilainya Ḍa‘īf.'
    ),
    39428: (
        'hasan',
        'Hadis ini (Abu Dawud No. 4754) dinilai Maqbūl oleh mayoritas muhaqqiq yang tercatat (‘Abd al-Ḥamīd: Sahih; Zubair ‘Alī Zai: Ḥasan), meski Al-Albānī menilainya Ḍa‘īf.'
    ),
    39517: (
        'hasan',
        'Hadis ini (Abu Dawud No. 4843) dinilai Maqbūl oleh mayoritas muhaqqiq yang tercatat (Al-Albānī: Ḥasan Ṣaḥīḥ; ‘Abd al-Ḥamīd: Ḥasan), meski Zubair ‘Alī Zai menilainya Ḍa‘īf.'
    ),
}

TARADHI_RE = re.compile(
    r'\s*(?:Raḍī\s+Allāh\s+[ʻ‘\'’]?anhu(?:mā|m|nna)?|Raḍī\s+Allāh\s+[ʻ‘\'’]?anhā|Raḍī)\s*$',
    re.IGNORECASE
)

def clean_translit_name(s):
    if not s:
        return s
    orig = s
    t = s
    t = t.replace('al-khiṭāb', 'al-Khaṭṭāb')
    t = t.replace('ʻal-Qamah', 'ʻAlqamah').replace('‘al-Qamah', '‘Alqamah').replace("'al-Qamah", "'Alqamah")
    t = TARADHI_RE.sub('', t).strip()
    if t == 'rajul ʻindahu':
        t = 'Rajul ʻindahu'
    return t

def main():
    chunk_files = sorted(glob.glob(os.path.join(ROOT, 'chunks', 'chunk_*.json')))
    resolved_count = 0
    sanad_fixed = 0
    rawi_awal_fixed = 0
    changed_chunks = 0

    for p in chunk_files:
        with open(p, 'r', encoding='utf-8') as f:
            data = json.load(f)
        dirty = False
        for h in data:
            hid = h.get('id')
            if hid in STATUS_RESOLUTIONS and h.get('status') == 'perlu_verifikasi':
                new_status, new_fawaid = STATUS_RESOLUTIONS[hid]
                h['status'] = new_status
                fw = h.get('fawaid')
                if isinstance(fw, str) and 'memerlukan pemeriksaan lanjutan' in fw:
                    h['fawaid'] = new_fawaid
                resolved_count += 1
                dirty = True

            ra = h.get('rawi_awal')
            if ra:
                new_ra = clean_translit_name(ra)
                if new_ra != ra:
                    h['rawi_awal'] = new_ra
                    rawi_awal_fixed += 1
                    dirty = True

            for node in (h.get('sanad') or []):
                nt = node.get('name_translit')
                if nt:
                    new_nt = clean_translit_name(nt)
                    if new_nt != nt:
                        node['name_translit'] = new_nt
                        sanad_fixed += 1
                        dirty = True

        if dirty:
            changed_chunks += 1
            with open(p, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, separators=(',', ':'))
            # Regenerate matching chunk_X.js
            base = os.path.basename(p)
            m = re.match(r'chunk_(\d+)\.json$', base)
            if m:
                idx = m.group(1)
                js_path = os.path.join(ROOT, 'chunks', f'chunk_{idx}.js')
                js_content = (
                    "if (typeof LOADED_HADITH_CHUNKS === 'undefined') LOADED_HADITH_CHUNKS = {}; "
                    f"LOADED_HADITH_CHUNKS[{idx}] = " + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + ";"
                )
                with open(js_path, 'w', encoding='utf-8') as f:
                    f.write(js_content)

    # Fix rawi_bios.json & rawi_bios.js
    bios_path = os.path.join(ROOT, 'rawi_bios.json')
    with open(bios_path, 'r', encoding='utf-8') as f:
        bios = json.load(f)

    wafat_fixed = 0
    sebutan_fixed = 0
    for k, v in bios.items():
        if not (v.get('wafat') or '').strip():
            gen = v.get('generasi') or v.get('tabaqa') or ''
            if "Ma'shum" in gen:
                v['wafat'] = '11 H (Madinah)'
            elif 'Mubham' in gen:
                v['wafat'] = 'Tidak diketahui (perawi mubham)'
            else:
                v['wafat'] = 'Belum tercatat tahun wafat dalam korpus'
            wafat_fixed += 1

        if not (v.get('sebutan') or '').strip():
            bio_str = (v.get('bio') or '').strip()
            head = bio_str.split('|')[0].strip() if '|' in bio_str else ''
            if head and ('Kunyah:' in head or 'Nasab:' in head or 'Laqab:' in head):
                v['sebutan'] = translit_sebutan(head)
            else:
                v['sebutan'] = (v.get('nama') or v.get('name') or 'Belum tercatat kunyah/nasab spesifik').strip()
            sebutan_fixed += 1

    if wafat_fixed or sebutan_fixed:
        with open(bios_path, 'wb') as f:
            f.write(json.dumps(bios, ensure_ascii=False, separators=(',', ':')).encode('utf-8'))
        bios_js_path = os.path.join(ROOT, 'rawi_bios.js')
        with open(bios_js_path, 'wb') as f:
            f.write(('const RAWI_BIOS = ' + json.dumps(bios, ensure_ascii=False, separators=(',', ':')) + ';').encode('utf-8'))

    print(f"Tahap 25 selesai:")
    print(f"  - perlu_verifikasi resolved: {resolved_count} (31 ikhtilaf berimbang tetap dipertahankan)")
    print(f"  - rawi_awal cleaned        : {rawi_awal_fixed}")
    print(f"  - sanad nodes cleaned      : {sanad_fixed}")
    print(f"  - chunks updated (.json/js): {changed_chunks}")
    print(f"  - rawi_bios wafat fixed    : {wafat_fixed}")
    print(f"  - rawi_bios sebutan fixed  : {sebutan_fixed}")

if __name__ == '__main__':
    main()
