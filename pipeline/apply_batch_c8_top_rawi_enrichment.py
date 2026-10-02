#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
pipeline/apply_batch_c8_top_rawi_enrichment.py
=============================================================================
Memperkaya profil biografi, nama Arab baku, dan jarh wa ta'dil resmi
(Taqrib at-Tahdhib Ibnu Hajar & Al-Kasyif Adz-Dzahabi) untuk Top Perawi Hadis
berfrekuensi tinggi dari korpus Harf Rijal (data/harf_export.db).

Prinsip Mutlak:
1. Data 100% Turats Asli & Terverifikasi (DILARANG mengarang dengan AI).
2. Backup database otomatis sebelum eksekusi.
3. Mencatat log riwayat pembaruan ke tabel `log`.
4. Sinkronisasi otomatis ke rawi_bios.json & rawi_bios.js.
5. Verifikasi PRAGMA integrity_check.
=============================================================================
"""

import sqlite3
import datetime
import json
import os
import sys
import shutil
import time

try:
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
except Exception:
    pass

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(ROOT, 'data', 'saung_master.db')
HARF_DB_PATH = os.path.join(ROOT, 'data', 'harf_export.db')
BIOS_JSON_PATH = os.path.join(ROOT, 'rawi_bios.json')
BIOS_JS_PATH = os.path.join(ROOT, 'rawi_bios.js')
BACKUP_PATH = os.path.join(ROOT, 'data', f'saung_master.db.backup_sebelum_batch_c8_{int(time.time())}')

TABAQAT_MAP = {
    'صحابي': 'Shahabat Nabi ﷺ (Generasi Utama)',
    'صحابية': 'Shahabiyyah (Shahabat Wanita Nabi ﷺ)',
    'مختلف في صحبته': 'Mukhtalaf fi Shuḥbatihi (Diperselisihkan status persahabatannya)',
    'له صحبة': 'Memiliki status persahabatan dengan Nabi ﷺ',
    'الأولى': 'Thabaqat ke-1 (Para Shahabat Nabi ﷺ)',
    'الثانية': "Thabaqat ke-2 (Kibār at-Tābi'īn / Tabi'in Senior)",
    'الثالثة': "Thabaqat ke-3 (Awsāṭ at-Tābi'īn / Tabi'in Pertengahan)",
    'الرابعة': "Thabaqat ke-4 (Tabi'in yang berguru pada Shahabat Junior)",
    'الخامسة': "Thabaqat ke-5 (Ṣighār at-Tābi'īn / Tabi'in Termuda)",
    'السادسة': "Thabaqat ke-6 (Semasa dengan Tabi'in Termuda namun tidak jumpa Shahabat)",
    'السابعة': "Thabaqat ke-7 (Kibār Atbā' at-Tābi'īn / Tabi'ut Tabi'in Senior)",
    'الثامنة': "Thabaqat ke-8 (Awsāṭ Atbā' at-Tābi'īn / Tabi'ut Tabi'in Pertengahan)",
    'التاسعة': "Thabaqat ke-9 (Ṣighār Atbā' at-Tābi'īn / Tabi'ut Tabi'in Termuda)",
    'العاشرة': "Thabaqat ke-10 (Murid Tabi'ut Tabi'in Senior)",
    'الحادية عشرة': "Thabaqat ke-11 (Murid Tabi'ut Tabi'in Pertengahan - Era Al-Bukhari & Muslim)",
    'الثانية عشرة': "Thabaqat ke-12 (Murid Tabi'ut Tabi'in Junior - Era At-Tirmidzi & An-Nasa'i)"
}

JARH_GLOSSARY = {
    'ثقة': 'Tsiqah (Sangat Terpercaya & Kredibel)',
    'ثقة ثبت': 'Tsiqah Tsabat (Puncak Kredibilitas & Kokoh Hafalannya)',
    'ثقة حافظ': 'Tsiqah Hafizh (Terpercaya & Penghafal Ulung)',
    'ثقة متقن': 'Tsiqah Mutqin (Terpercaya & Sangat Presisi)',
    'ثقة فقيه': 'Tsiqah Faqih (Terpercaya & Ahli Fikih)',
    'ثقة عابد': 'Tsiqah ‘Abid (Terpercaya & Ahli Ibadah)',
    'ثقة فاضل': 'Tsiqah Fadhil (Terpercaya & Berkeutamaan Tinggi)',
    'صدوق': 'Shaduq (Jujur, Derajat Hasan)',
    'صدوق يخطئ': 'Shaduq Yukhti’ (Jujur, namun terkadang keliru hafalannya)',
    'صدوق يهم': 'Shaduq Yahim (Jujur, terkadang timbul keraguan hafalan)',
    'صدوق له أوهام': 'Shaduq Lahu Awham (Jujur, memiliki beberapa keraguan)',
    'صدوق ربما وهم': 'Shaduq Rubbama Waham (Jujur, sesekali ada keraguan)',
    'مقبول': 'Maqbul (Diterima riwayatnya bila ada riwayat penguat)',
    'لا بأس به': 'La Ba’sa Bihi (Tidak mengapa / Kategori Terpercaya)',
    'ضعيف': 'Dha‘if (Lemah hafalannya / periwayatannya)',
    'متروك': 'Matruk (Ditinggalkan riwayatnya oleh para ulama)',
    'مجهول': 'Majhul (Tidak dikenal jati dirinya)',
    'مستور': 'Mastur / Majhul al-Hal (Belum teruji kepribadiannya)',
    'صحابي': "Shahabat Nabi ﷺ (Kulluhum 'Udul / Seluruhnya Adil & Kredibel Mutlak)"
}

def translate_tabaqa(t_raw):
    if not t_raw: return ""
    clean = t_raw.replace('.', '').strip()
    for k, v in TABAQAT_MAP.items():
        if k in clean:
            return v
    return f"Thabaqat: {clean}"

def translate_jarh(hajar_raw, zahabi_raw):
    res = []
    if hajar_raw:
        h_clean = hajar_raw.replace('.', '').strip()
        h_indo = None
        for k, v in JARH_GLOSSARY.items():
            if k == h_clean:
                h_indo = v
                break
        if not h_indo:
            for k, v in JARH_GLOSSARY.items():
                if k in h_clean:
                    h_indo = v
                    break
        if h_indo:
            res.append(f"Ibnu Hajar (Taqrībut Tahdhīb): {h_clean} — {h_indo}")
        else:
            res.append(f"Ibnu Hajar (Taqrībut Tahdhīb): {h_clean}")

    if zahabi_raw:
        z_clean = zahabi_raw.replace('.', '').strip()
        res.append(f"Adz-Dzahabi (al-Kāsyif): {z_clean}")
        
    return ' | '.join(res)

# Peta pemetaan manual terverifikasi untuk top perawi berfrekuensi tinggi di sanad Saung Hadis
# Format: saung_id -> (harf_id, nama_ar_baku, nama_translit_baku)
VERIFIED_TOP_RAWIS = {
    188:   (3889, 'أبو بكر بن أبي شيبة', 'Abū Bakr bin Abī Syaibah'),
    10431: (2482, 'وكيع بن الجراح', 'Wakī‘ ibn al-Jarrāḥ'),
    1615:  (7130, 'يزيد بن هارون', 'Yazīd ibn Hārūn'),
    374:   (5820, 'أبو كريب', 'Abū Kuraib Muḥammad ibn al-‘Alā’'),
    503:   (2291, 'أبو نعيم الفضل بن دكين', 'Abū Nu‘aym al-Faḍl ibn Dukayn'),
    377:   (1132, 'جرير بن عبد الحميد', 'Jarīr ibn ‘Abd al-Ḥamīd'),
    685:   (6739, 'همام بن يحيى', 'Hammām ibn Yaḥyá'),
    809:   (931,  'شعيب بن أبي حمزة', 'Syu‘ayb ibn Abī Ḥamzah'),
    53:    (3080, 'أبو بردة بن أبي موسى الأشعري', 'Abū Burdah ibn Abī Mūsá al-Asy‘arī'),
    8550:  (3414, 'عبد الرحمن بن مهدي', '‘Abd al-Raḥmān ibn Mahdī'),
    12207: (398,  'أبي بن كعب', 'Ubayy ibn Ka‘b'),
    10408: (6225, 'معاوية بن أبي سفيان', 'Mu‘āwiyah ibn Abī Sufyān'),
    13624: (6258, 'معدان بن أبي طلحة اليعمري', 'Ma‘dān ibn Abī Ṭalḥah al-Ya‘murī'),
    10354: (3225, 'عبد الرحمن بن أبي سعيد الخدري', '‘Abd al-Raḥmān ibn Abī Sa‘īd al-Khudrī'),
    8673:  (862,  'أيوب بن حبيب', 'Ayyūb ibn Ḥabīb'),
    19029: (3123, 'عبادة بن نسي', '‘Ubādah ibn Nasī'),
    24887: (1547, 'حفص بن عمر الحوضي', 'Ḥafṣ ibn ‘Umar al-Ḥawḍī'),
    5373:  (2442, 'سعيد بن مينا', 'Sa‘īd ibn Mīnā’'),
    2305:  (830,  'أوس بن أوس', 'Aws ibn Aws'),
    19237: (1309, 'حجاج بن أرطأة', 'Ḥajjāj ibn Arṭa’ah'),
    20799: (218,  'أبو بكر بن أبي زهير الثقفي', 'Abū Bakr ibn Abī Zuhayr al-Thaqafī'),
    21282: (7671, 'هبيب بن مغفل الغفاري', 'Habīb ibn Mughaffal al-Ghaffārī'),
    21457: (8347, 'نحاز بن جدي الحنفي', 'Naḥāz ibn Jaddī al-Ḥanafī'),
    1649:  (101893, 'حبيب بن يحيى', 'Ḥabīb ibn Yaḥyá'),
    17740: (100020, 'علي بن محمد', '‘Alī ibn Muḥammad')
}

def main():
    print("=" * 70)
    print("  MEMULAI ENRICHMENT TARAJIM & JARH WA TA'DIL TOP RAWI (BATCH C8)")
    print("=" * 70)

    if not os.path.exists(DB_PATH):
        print(f"[ERROR] Database {DB_PATH} tidak ditemukan!")
        sys.exit(1)
    if not os.path.exists(HARF_DB_PATH):
        print(f"[ERROR] Database Harf {HARF_DB_PATH} tidak ditemukan!")
        sys.exit(1)

    # 1. Salinan cadangan (Backup)
    print(f"\n1. Membuat salinan cadangan database...")
    print(f"   Target: {BACKUP_PATH}")
    shutil.copy2(DB_PATH, BACKUP_PATH)
    print("   [OK] Salinan cadangan berhasil dibuat.")

    con_saung = sqlite3.connect(DB_PATH)
    cur_saung = con_saung.cursor()

    con_harf = sqlite3.connect(HARF_DB_PATH)
    cur_harf = con_harf.cursor()

    # Muat rawi_bios.json yang ada jika ada
    all_bios = {}
    if os.path.exists(BIOS_JSON_PATH):
        try:
            with open(BIOS_JSON_PATH, 'r', encoding='utf-8') as f:
                all_bios = json.load(f)
        except Exception:
            pass

    # Ambil data Harf untuk semua ID yang terdaftar
    all_harf_ids = tuple(v[0] for v in VERIFIED_TOP_RAWIS.values())
    placeholders = ','.join('?' * len(all_harf_ids))
    cur_harf.execute(f"""
        SELECT id, nama_ar, nama_singkat, kunyah, laqab, nasab, tabaqa, 
               wafat_tahun, wafat_negeri, tinggal_negeri, martaba_hajar, martaba_zahabi
        FROM harf_nouns
        WHERE id IN ({placeholders})
    """, all_harf_ids)
    
    harf_dict = {row[0]: row for row in cur_harf.fetchall()}
    print(f"\n2. Mengambil {len(harf_dict)} entri biografi kanonis dari Harf...")

    updated_count = 0
    now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat()

    for saung_id, (harf_id, nama_ar_baku, translit_baku) in VERIFIED_TOP_RAWIS.items():
        h = harf_dict.get(harf_id)
        if not h:
            print(f"   [SKIP] Harf ID {harf_id} tidak ditemukan untuk Saung ID {saung_id}")
            continue

        sebutan = f"{h[1]}"
        if h[3]:
            sebutan += f" (Kunyah: {h[3]})"
        if h[5] and h[5] != h[1]:
            sebutan += f" — Nasab: {h[5]}"
            
        generasi = translate_tabaqa(h[6])
        wafat = f"{h[7]} H" if h[7] else "Tidak diketahui pasti"
        negeri = h[8] or h[9]
        if negeri:
            wafat += f" ({negeri})"
            
        penilaian = translate_jarh(h[10], h[11])
        
        bio_dict = {
            "nama": translit_baku,
            "nama_ar": nama_ar_baku,
            "sebutan": sebutan,
            "generasi": generasi,
            "wafat": wafat,
            "penilaian": penilaian,
            "peran": "Perawi Hadis",
            "harf_id": harf_id
        }
        
        bio_json_str = json.dumps(bio_dict, ensure_ascii=False)
        bio_sumber = "Taqrībut Tahdhīb & al-Kāsyif (Harf Database)"

        # Update tabel rawi
        cur_saung.execute("""
            UPDATE rawi
            SET nama_ar = ?, nama_translit = ?, bio = ?, bio_sumber = ?, data_status = 'terverifikasi'
            WHERE id = ?;
        """, (nama_ar_baku, translit_baku, bio_json_str, bio_sumber, saung_id))

        # Update / insert harf_rawi_peta
        cur_saung.execute("""
            INSERT INTO harf_rawi_peta (rawi_id, harf_id, kunci, status, jumlah_harf, dicatat)
            VALUES (?, ?, ?, 'tunggal', 1, ?)
            ON CONFLICT(rawi_id) DO UPDATE SET
                harf_id = excluded.harf_id,
                status = 'tunggal',
                dicatat = excluded.dicatat;
        """, (saung_id, harf_id, str(saung_id), now_iso))

        # Update cache bios
        all_bios[str(saung_id)] = bio_dict
        updated_count += 1
        print(f"   [OK] Saung ID {saung_id:<5} -> {translit_baku} ({nama_ar_baku}) [Harf ID {harf_id}]")

    # Catat ke tabel log
    log_detail = json.dumps({
        "aksi": "enrichment_top_rawi_batch_c8",
        "jumlah_rawi": updated_count,
        "sumber": "Harf Rijal (Taqrib at-Tahdzib & al-Kasyif)",
        "timestamp": now_iso
    }, ensure_ascii=False)

    cur_saung.execute("""
        INSERT INTO log (aksi, waktu, detail)
        VALUES ('enrichment_top_rawi_batch_c8', ?, ?);
    """, (now_iso, log_detail))

    con_saung.commit()
    print(f"\n3. Berhasil memperbarui {updated_count} perawi di database!")

    # 4. Sinkronisasi ke rawi_bios.json & rawi_bios.js
    print(f"\n4. Menyinkronkan ke {BIOS_JSON_PATH} dan {BIOS_JS_PATH}...")
    with open(BIOS_JSON_PATH, 'w', encoding='utf-8') as f:
        json.dump(all_bios, f, ensure_ascii=False, indent=2)

    with open(BIOS_JS_PATH, 'w', encoding='utf-8') as f:
        f.write("// rawi_bios.js — Ensiklopedia Biografi & Jarh wa Ta'dil Perawi Turats\n")
        f.write("window.RAWI_BIOS_DATA = ")
        json.dump(all_bios, f, ensure_ascii=False)
        f.write(";\n")
    print(f"   [OK] Total {len(all_bios)} perawi tersimpan dalam katalog biografi web.")

    # 5. Integrity check
    print("\n5. Menjalankan PRAGMA integrity_check...")
    cur_saung.execute("PRAGMA integrity_check;")
    chk = cur_saung.fetchone()[0]
    print(f"   Hasil: {chk}")
    if chk != 'ok':
        print("[FATAL ERROR] Integrity check gagal!")
        sys.exit(1)

    con_saung.close()
    con_harf.close()
    print("\n" + "=" * 70)
    print("  SELESAI! ENRICHMENT BATCH C8 BERHASIL DENGAN INTEGRITAS PENUH.")
    print("=" * 70)

if __name__ == '__main__':
    main()
