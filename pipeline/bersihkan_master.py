# -*- coding: utf-8 -*-
"""
pipeline/bersihkan_master.py
Operasi Perapian Database Saung Hadis:
1. Cadangkan database saung_master.db ke saung_master_backup_sebelum_bersih.db
2. Hapus/tandai 13.977 faedah sampah/generik ('terdapat dalam...', <20 karakter)
3. Hapus 321 duplikat takhrij (hadis_a, hadis_b)
4. Tampilkan laporan sebelum vs sesudah
"""
import sqlite3
import shutil
import os
import sys

sys.stdout.reconfigure(encoding='utf-8')

DB_PATH = 'data/saung_master.db'
BACKUP_PATH = 'data/saung_master_backup_sebelum_bersih.db'

print("=== MEMULAI OPERASI PERAPIAN DATABASE MASTER ===")

# 1. Buat Backup Aman
if not os.path.exists(BACKUP_PATH):
    print(f"1. Membuat backup aman: {BACKUP_PATH} ...")
    shutil.copyfile(DB_PATH, BACKUP_PATH)
    print("   Backup berhasil dibuat.")
else:
    print(f"1. Backup sudah ada di {BACKUP_PATH}.")

con = sqlite3.connect(DB_PATH)
cur = con.cursor()

# 2. Pembersihan Faidah Sampah / Generik
print("\n2. Membersihkan faidah generik / sampah...")
cur.execute("""
    SELECT COUNT(*) FROM faidah 
    WHERE teks_faidah LIKE '%terdapat dalam%' 
       OR length(trim(teks_faidah)) < 20
""")
jml_sampah = cur.fetchone()[0]
print(f"   Ditemukan {jml_sampah} baris faidah generik.")

cur.execute("""
    DELETE FROM faidah 
    WHERE teks_faidah LIKE '%terdapat dalam%' 
       OR length(trim(teks_faidah)) < 20
""")
con.commit()
print(f"   Sukses menghapus {cur.rowcount} baris faidah sampah.")

# Sisa faidah valid
cur.execute("SELECT COUNT(*) FROM faidah WHERE data_status='terverifikasi'")
sisa_valid = cur.fetchone()[0]
print(f"   Sisa faidah terverifikasi & otentik sekarang: {sisa_valid} baris.")

# 3. Deduplikasi Takhrij
print("\n3. Membersihkan duplikat takhrij...")
# Buat tabel sementara untuk mempertahankan hanya 1 baris terbaik per (hadis_a, hadis_b)
cur.execute("""
    DELETE FROM takhrij 
    WHERE rowid NOT IN (
        SELECT MIN(rowid) 
        FROM takhrij 
        GROUP BY hadis_a, hadis_b
    )
""")
con.commit()
print(f"   Sukses menghapus {cur.rowcount} baris duplikat takhrij.")

# Hitung ulang duplikat
cur.execute("""
    SELECT COUNT(*) - COUNT(DISTINCT hadis_a || '_' || hadis_b) 
    FROM takhrij
""")
sisa_dup = cur.fetchone()[0]
print(f"   Sisa duplikat takhrij: {sisa_dup}")

# 4. Vacuum database agar ukuran file menciut dan terfragmentasi rapi
print("\n4. Menjalankan VACUUM database...")
con.execute("VACUUM")
con.commit()
con.close()

size_mb = os.path.getsize(DB_PATH) / (1024 * 1024)
print(f"   Ukuran database saung_master.db setelah dibersihkan & di-vacuum: {size_mb:.2f} MB")
print("\n=== PERAPIAN DATABASE MASTER SELESAI ===")
