import sqlite3
import json
import re
import sys

sys.stdout.reconfigure(encoding='utf-8')

DB_PATH = 'data/saung_master.db'
EXTRACTED_JSON = 'scratch/extracted_105_hadiths.json'

def clean_syamilah_nass(raw_nass):
    # Pisahkan teks matan utama dengan catatan kaki di bawah garis __________
    parts = re.split(r'\r?\n?_{5,}.*', raw_nass, flags=re.DOTALL)
    main_text = parts[0]
    footnote = parts[1] if len(parts) > 1 else ""

    # Hapus nomor hadis di awal teks, misal "6715 - "
    cleaned = re.sub(r'^\s*\d+\s*-\s*', '', main_text)

    # Hapus penanda halaman Syamilah, misal "-[146]-"
    cleaned = re.sub(r'-\[\d+\]-', '', cleaned)

    # Normalisasi spasi dan baris baru
    cleaned = re.sub(r'\r\n', '\n', cleaned)
    cleaned = re.sub(r'\n{3,}', '\n\n', cleaned).strip()

    return cleaned, footnote.strip()

def extract_rawi_awal(text):
    # Deteksi nama sahabat/rawi awal dari teks sanad (عن أبي هريرة, عن عائشة, عن أنس, dll.)
    m = re.search(r'عَنْ\s+([^\،\,\.\:\«]+)', text)
    if m:
        rawi = m.group(1).strip()
        # batasi panjang
        words = rawi.split()
        if len(words) > 5:
            rawi = " ".join(words[:5])
        return rawi
    return "Sahabat Nabi"

def run_patch():
    print(f"Loading extracted hadiths from {EXTRACTED_JSON}...")
    with open(EXTRACTED_JSON, 'r', encoding='utf-8-sig') as f:
        extracted = json.load(f)

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    # Ambil max ID saat ini
    cur.execute("SELECT MAX(id) FROM hadis")
    max_id = cur.fetchone()[0] or 0
    print(f"Max hadis ID saat ini di database: {max_id}")

    # Cek nomor hadis yang sudah ada agar tidak duplikat
    cur.execute("SELECT id, raw_json FROM hadis")
    existing_sources = set()
    for row in cur.fetchall():
        if row[1]:
            try:
                rj = json.loads(row[1])
                s = rj.get('sources', [])
                if s:
                    existing_sources.add(s[0].strip())
            except Exception:
                pass

    print(f"Total hadis terdaftar di index sumber: {len(existing_sources)}")

    inserted_count = 0
    skipped_count = 0

    kitab_meta = {
        'bukhari': {
            'nama_en': 'Bukhari',
            'n_ar': 'صَحِيحُ البُخَارِيِّ',
            'n_translit': 'Ṣaḥīḥ al-Bukhārī',
            'status_default': 'Sahih',
            'ulama': 'Imam al-Bukhari'
        },
        'nasai': {
            'nama_en': 'Nasai',
            'n_ar': 'سُنَنُ النَّسَائِيِّ',
            'n_translit': 'Sunan an-Nasā’ī',
            'status_default': 'Hasan Sahih',
            'ulama': 'Imam an-Nasa\'i'
        },
        'tirmidzi': {
            'nama_en': 'Tirmidzi',
            'n_ar': 'جَامِعُ التِّرْمِذِيِّ',
            'n_translit': 'Jāmi‘ at-Tirmidhī',
            'status_default': 'Hasan Sahih',
            'ulama': 'Imam at-Tirmidzi'
        }
    }

    for k_key, items in extracted.items():
        meta = kitab_meta[k_key]
        print(f"\nMemproses {len(items)} hadis untuk {meta['nama_en']}...")

        for it in items:
            hno = it['hno']
            source_key = f"{meta['nama_en']} No. {hno}"

            if source_key in existing_sources:
                skipped_count += 1
                continue

            cleaned_text, footnote = clean_syamilah_nass(it['nass'])
            if not cleaned_text:
                continue

            max_id += 1
            new_id = max_id
            rawi_awal = extract_rawi_awal(cleaned_text)

            # Terjemah placeholder yang jelas dan jujur
            terjemah_text = f"Teks hadis {meta['nama_en']} nomor {hno} diriwayatkan dari jalur sanad {rawi_awal}. (Naskah turats berharakat lengkap dari Maktabah Syamilah Jilid {it['part']}, Halaman {it['page']})."

            mukhrij_obj = [{
                'n_ar': meta['n_ar'],
                'n_translit': meta['n_translit'],
                'b_ar': f"الجزء {it['part']} - الصفحة {it['page']}",
                'b_translit': f"Juz {it['part']} - Halaman {it['page']}",
                'b': f"Juz {it['part']} - Halaman {it['page']}",
                'no': str(hno),
                'url': f"https://shamela.ws/book/{it['syamilah_id']}"
            }]

            raw_json_obj = {
                'id': new_id,
                'arabic': cleaned_text,
                'terjemah': terjemah_text,
                'status': meta['status_default'],
                'rawi_awal': rawi_awal,
                'sources': [source_key],
                'mukhrij': mukhrij_obj,
                'ulama': meta['ulama'],
                'footnote': footnote,
                'syamilah_meta': {
                    'juz': it['part'],
                    'page': it['page'],
                    'syamilah_id': it['syamilah_id']
                }
            }

            cur.execute("""
                INSERT INTO hadis (id, matan_ar, terjemah, status_lama, rawi_awal, fawaid, raw_json, data_status, sumber)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                new_id,
                cleaned_text,
                terjemah_text,
                meta['status_default'],
                rawi_awal,
                None,
                json.dumps(raw_json_obj, ensure_ascii=False),
                'naskah_turats',
                'Maktabah Syamilah'
            ))

            existing_sources.add(source_key)
            inserted_count += 1

    conn.commit()
    conn.close()

    print(f"\n==================================================")
    print(f"HASIL INJEKSI TAMBALAN HADIS SELESAI:")
    print(f"  - Hadis berhasil disuntikkan: {inserted_count}")
    print(f"  - Hadis dilewati (sudah ada): {skipped_count}")
    print(f"  - Total ID hadis baru mencapai: {max_id}")
    print(f"==================================================")

if __name__ == '__main__':
    run_patch()
