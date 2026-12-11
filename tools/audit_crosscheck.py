#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
tools/audit_crosscheck.py
Gerbang audit lintas-lapisan (Chunks <-> Slim Search Index <-> Rawi Bios <-> Kaidah Hadis).
Keluar dengan exit code 1 jika ada ketidakkonsistenan data.
"""

import glob
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding='utf-8')

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATUS_CODE_MAP = {
    'sahih': 's',
    'hasan': 'h',
    'hasan_sahih': 'hs',
    'sahih_atau_hasan': 'sh',
    'dhaif': 'd',
    'maudu': 'm',
    'munkar': 'mk',
    'perlu_verifikasi': 'pv',
}
AR_RE = re.compile(r'[\u0600-\u06FF]')
LLM_LEAK_RE = re.compile(r'Hmm,|pengguna meminta|Format output|standar thurath|standar keilmuan', re.I)


def main():
    errors = []
    chunk_files = sorted(glob.glob(os.path.join(ROOT, 'chunks', 'chunk_*.json')))
    chunk_map = {}

    for p in chunk_files:
        with open(p, 'r', encoding='utf-8') as f:
            data = json.load(f)
        for h in data:
            hid = h.get('id')
            chunk_map[hid] = h
            for fld in ('arabic', 'terjemah', 'status', 'rawi_awal'):
                if not (h.get(fld) or '').strip():
                    errors.append(f'Hadis #{hid}: field {fld} kosong')
            if LLM_LEAK_RE.search(h.get('terjemah') or ''):
                errors.append(f'Hadis #{hid}: terjemah mengandung kebocoran prompt LLM')
            if not h.get('sanad'):
                errors.append(f'Hadis #{hid}: sanad kosong')
            if not h.get('mukhrij'):
                errors.append(f'Hadis #{hid}: mukhrij kosong')

            if h.get('status') == 'perlu_verifikasi' and h.get('ulama'):
                ul = h['ulama']
                maqbul = sum(1 for u in ul if u.get('s') in ('sahih', 'hasan', 'hasan_sahih', 'sahih_atau_hasan'))
                mardud = sum(1 for u in ul if u.get('s') in ('dhaif', 'maudu', 'munkar'))
                if maqbul != mardud:
                    errors.append(f'Hadis #{hid}: perlu_verifikasi non-tied (maqbul={maqbul}, mardud={mardud})')

            for node in (h.get('sanad') or []):
                nt = node.get('name_translit') or ''
                if AR_RE.search(nt):
                    errors.append(f'Hadis #{hid}: sanad name_translit mengandung Arab ({nt[:30]})')

    # Check slim search index sync
    slim_path = os.path.join(ROOT, 'hadis_search_index_slim.json')
    with open(slim_path, 'r', encoding='utf-8') as f:
        slim = json.load(f)
    if len(slim) != len(chunk_map):
        errors.append(f'Slim index count ({len(slim)}) != chunks count ({len(chunk_map)})')
    for x in slim:
        hid = x.get('i')
        ch = chunk_map.get(hid)
        if not ch:
            errors.append(f'Slim index ID #{hid} tidak ditemukan di chunks')
            continue
        expected_code = STATUS_CODE_MAP.get(ch.get('status'))
        if expected_code and x.get('c') != expected_code:
            errors.append(f'Slim index ID #{hid} status mismatch: slim={x.get("c")} vs chunk={expected_code}')

    # Check rawi_bios completeness & transliteration
    bios_path = os.path.join(ROOT, 'rawi_bios.json')
    with open(bios_path, 'r', encoding='utf-8') as f:
        bios = json.load(f)
    for k, v in bios.items():
        for fld in ('nama', 'generasi', 'wafat', 'sebutan', 'penilaian'):
            val = (v.get(fld) or '').strip()
            if not val:
                errors.append(f'rawi_bios[{k}]: {fld} kosong')
            if fld in ('nama', 'generasi', 'wafat', 'sebutan') and AR_RE.search(val):
                errors.append(f'rawi_bios[{k}]: {fld} masih mengandung Arab ({val[:30]})')

    print('=== AUDIT CROSSCHECK LINTAS-LAPISAN ===')
    print(f'  Total hadis chunks : {len(chunk_map)}')
    print(f'  Total slim index   : {len(slim)}')
    print(f'  Total rawi_bios    : {len(bios)}')
    print(f'  Total temuan error : {len(errors)}')
    if errors:
        for e in errors[:20]:
            print('  [ERR]', e)
        sys.exit(1)
    print('  STATUS: LULUS 100% (0 ketidakkonsistenan)')


if __name__ == '__main__':
    main()
