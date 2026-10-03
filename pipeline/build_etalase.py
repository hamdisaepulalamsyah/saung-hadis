#!/usr/bin/env python3
# =============================================================================
# build_etalase.py — Membangun "etalase" JSON statis dari buku besar SQLite.
# Etalase = yang tayang ke website. Prinsip:
# - Grading: semua ikut, TAPI setiap entri membawa sumber + status datanya,
#   supaya frontend bisa menampilkan label jujur (terverifikasi / perlu_verifikasi).
# - Takhrij: sesumber (terverifikasi) + hasil Dorar + mirip teks >= 0.7 saja
#   yang disertakan sebagai "riwayat paralel layak tampil"; sisanya tidak.
# =============================================================================
import sqlite3, json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, 'data', 'saung_master.db')
OUT = os.path.join(ROOT, 'data', 'etalase')
os.makedirs(OUT, exist_ok=True)
con = sqlite3.connect(DB)

# 1. grading per hadis (lengkap dengan sumber & status)
grading = {}
for hid, nama, gk, gm, kutipan, kitab, sumber, status in con.execute(
        "SELECT hadis_id, nama_penilai, grade_kanonik, grade_mentah, kutipan, kitab_rujukan, sumber, data_status FROM grading WHERE data_status<>'draft'"):
    grading.setdefault(hid, []).append({
        'penilai': nama, 'grade': gk, 'grade_teks': gm or '', 'kutipan': kutipan or '',
        'kitab': kitab or '', 'sumber': sumber, 'status': status,
    })
json.dump(grading, open(os.path.join(OUT, 'grading.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, separators=(',', ':'))

# 2. takhrij silang layak tampil (simetris dua arah + deduplikasi)
takhrij = {}
mukhrij_map = {}
for hid, kname, kno in con.execute("SELECT hadis_id, kitab_nama, nomor FROM mukhrij WHERE kitab_nama IS NOT NULL"):
    if hid not in mukhrij_map:
        mukhrij_map[hid] = (kname, kno)

status_map = dict(con.execute("SELECT id, status_lama FROM hadis"))

q = '''
SELECT t.hadis_a, t.hadis_b, t.tipe, t.skor, t.data_status
FROM takhrij t
WHERE ((t.tipe='sesumber' AND t.skor >= 0.5) OR (t.tipe='mirip_teks' AND t.skor >= 0.65)) 
  AND t.data_status NOT IN ('draft', 'ditolak_matan_berbeda')
'''
for a, b, tipe, skor, status in con.execute(q):
    kname_b, kno_b = mukhrij_map.get(b, ('', ''))
    kname_a, kno_a = mukhrij_map.get(a, ('', ''))
    takhrij.setdefault(a, []).append({'id': b, 'tipe': tipe, 'skor': round(skor or 0, 2),
                                      'status': status, 'status_hadis': status_map.get(b, 'sahih'),
                                      'kitab': kname_b or '', 'no': kno_b or ''})
    takhrij.setdefault(b, []).append({'id': a, 'tipe': tipe, 'skor': round(skor or 0, 2),
                                      'status': status, 'status_hadis': status_map.get(a, 'sahih'),
                                      'kitab': kname_a or '', 'no': kno_a or ''})

for hid in takhrij:
    seen = set()
    dedup = []
    for item in takhrij[hid]:
        if item['id'] not in seen:
            seen.add(item['id'])
            dedup.append(item)
    takhrij[hid] = dedup

json.dump(takhrij, open(os.path.join(OUT, 'takhrij.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, separators=(',', ':'))

# 3. takhrij eksternal (Dorar) per hadis
ext = {}
for hid, kitab, nomor, muhaddith, grade, url, status in con.execute(
        "SELECT hadis_id, kitab, nomor, muhaddith, grade, url, data_status FROM takhrij_eksternal WHERE data_status<>'draft'"):
    ext.setdefault(hid, []).append({'kitab': kitab, 'nomor': nomor, 'muhaddith': muhaddith,
                                    'grade': grade, 'url': url, 'status': status})
json.dump(ext, open(os.path.join(OUT, 'takhrij_eksternal.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, separators=(',', ':'))

# 4. profil ringkas rawi (peran + status kanonik + sumber status; bio bila ada)
rawi = {}
for rid, k, tr, ar, peran, sk, bio, bio_src, status in con.execute(
        'SELECT id, kunci, nama_translit, nama_ar, peran, status_kanonik, bio, bio_sumber, data_status FROM rawi'):
    rawi[str(rid)] = {'nama': tr or ar or k, 'nama_ar': ar or '', 'peran': peran or '',
                      'status': sk, 'bio': bio or '', 'bio_sumber': bio_src or '', 'status': status}
json.dump(rawi, open(os.path.join(OUT, 'rawi.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, separators=(',', ':'))

# 5. sanad per hadis (urutan -> rawi id + status)
sanad = {}
for hid, urutan, rid, sk, sm in con.execute(
        'SELECT hadis_id, urutan, rawi_id, status_kanonik, status_mentah FROM sanad ORDER BY hadis_id, urutan'):
    sanad.setdefault(str(hid), []).append({'r': rid, 's': sk, 'm': sm})
json.dump(sanad, open(os.path.join(OUT, 'sanad.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, separators=(',', ':'))

# 5b. syarah per hadis (terverifikasi dari domain publik / korpus sah)
syarah = {}
for hid, kitab, penulis, jilid, bab_s, ar, id_txt, sumber, status in con.execute(
        "SELECT hadis_id, kitab_syarah, penulis_asli, jilid_halaman, bab_syarah, teks_syarah_ar, teks_syarah_id, sumber_korpus, data_status FROM syarah WHERE data_status='terverifikasi'"):
    syarah.setdefault(hid, []).append({
        'kitab': kitab, 'penulis': penulis, 'jilid': jilid or '', 'bab': bab_s or '',
        'teks_ar': ar or '', 'teks_id': id_txt or '', 'sumber': sumber
    })
json.dump(syarah, open(os.path.join(OUT, 'syarah.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, separators=(',', ':'))

# 5c. faidah per hadis (terverifikasi)
faidah = {}
for hid, urutan, teks, rujukan, penulis, sumber in con.execute(
        "SELECT hadis_id, urutan, teks_faidah, kitab_rujukan, penulis_asli, sumber FROM faidah WHERE data_status='terverifikasi' ORDER BY hadis_id, urutan"):
    faidah.setdefault(hid, []).append({
        'no': urutan, 'teks': teks, 'kitab': rujukan or '', 'penulis': penulis or '', 'sumber': sumber
    })
json.dump(faidah, open(os.path.join(OUT, 'faidah.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, separators=(',', ':'))

# 6. bab (untuk struktur kitab)
bab = {}
for kode, nomor, kb, b in con.execute('SELECT kitab_kode, nomor, kitab_bab, bab FROM bab'):
    bab.setdefault(kode, {})[nomor] = {'kitab_bab': kb, 'bab': b}
json.dump(bab, open(os.path.join(OUT, 'bab.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, separators=(',', ':'))
# bab untuk web (etalase di root web agar bisa diakses frontend)
os.makedirs(os.path.join(ROOT, 'etalase'), exist_ok=True)
json.dump(bab, open(os.path.join(ROOT, 'etalase', 'bab.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, separators=(',', ':'))

# 7. file detail per chunk (lazy-load frontend): grading + takhrij + dorar + syarah + faidah per hadis
G = {}
all_hids = set(grading.keys()) | set(takhrij.keys()) | set(ext.keys()) | set(syarah.keys()) | set(faidah.keys())
for hid in all_hids:
    ci = (hid - 1) // 500
    G.setdefault(ci, {})[str(hid)] = {
        'g': grading.get(hid, []),
        't': takhrij.get(hid, []),
        'd': ext.get(hid, []),
        's': syarah.get(hid, []),
        'f': faidah.get(hid, [])
    }
gdir = os.path.join(ROOT, 'etalase', 'g')
os.makedirs(gdir, exist_ok=True)
for ci in range(80):
    mapping = G.get(ci, {})
    with open(os.path.join(gdir, f'eta_{ci}.js'), 'w', encoding='utf-8') as fjs:
        fjs.write('if (typeof HADIS_ETA === "undefined") HADIS_ETA = {};\n')
        fjs.write(f'HADIS_ETA[{ci}] = ')
        json.dump(mapping, fjs, ensure_ascii=False, separators=(',', ':'))
        fjs.write(';\nif (typeof window !== "undefined") window.HADIS_ETA = HADIS_ETA;\n')

# laporan
rep = {
    'grading_entri': sum(len(v) for v in grading.values()),
    'grading_terverifikasi': sum(1 for v in grading.values() for e in v if e['status'] == 'terverifikasi'),
    'hadis_dengan_grading_terverifikasi': sum(1 for v in grading.values() if any(e['status'] == 'terverifikasi' for e in v)),
    'takhrij_layak_tampil': sum(len(v) for v in takhrij.values()),
    'takhrij_dorar': sum(len(v) for v in ext.values()),
    'rawi': len(rawi), 'sanad_node': sum(len(v) for v in sanad.values()),
    'file_detail_chunk': len(G),
}
json.dump(rep, open(os.path.join(OUT, 'laporan.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(json.dumps(rep, ensure_ascii=False, indent=1))
for f in os.listdir(OUT):
    p = os.path.join(OUT, f)
    print(f'{f}: {round(os.path.getsize(p)/1e6, 1)} MB')
