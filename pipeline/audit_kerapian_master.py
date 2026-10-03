# -*- coding: utf-8 -*-
import sqlite3
import sys

# Set output encoding ke utf-8 agar aman di konsol Windows
sys.stdout.reconfigure(encoding='utf-8')

con = sqlite3.connect('data/saung_master.db')
cur = con.cursor()

print("=== AUDIT KERAPIAN DATABASE SAUNG HADIS ===")

# 1. Tabel HADIS
total_hadis = cur.execute("SELECT COUNT(*) FROM hadis").fetchone()[0]
hadis_empty_ar = cur.execute("SELECT COUNT(*) FROM hadis WHERE matan_ar IS NULL OR trim(matan_ar) = ''").fetchone()[0]
hadis_empty_tr = cur.execute("SELECT COUNT(*) FROM hadis WHERE terjemah IS NULL OR trim(terjemah) = ''").fetchone()[0]
hadis_dup_id = cur.execute("SELECT COUNT(*) - COUNT(DISTINCT id) FROM hadis").fetchone()[0]
print(f"\n1. Tabel HADIS: {total_hadis} baris")
print(f"   - Matan Arab kosong: {hadis_empty_ar}")
print(f"   - Terjemahan kosong/belum ada: {hadis_empty_tr}")
print(f"   - Duplikat ID: {hadis_dup_id}")

# 2. Tabel FAIDAH
total_faidah = cur.execute("SELECT COUNT(*) FROM faidah").fetchone()[0]
faidah_sampah = cur.execute("""
    SELECT COUNT(*) FROM faidah 
    WHERE teks_faidah LIKE '%terdapat dalam%' 
       OR length(trim(teks_faidah)) < 20
""").fetchone()[0]
faidah_valid = cur.execute("""
    SELECT COUNT(*) FROM faidah 
    WHERE data_status = 'terverifikasi'
      AND teks_faidah NOT LIKE '%terdapat dalam%' 
      AND length(trim(teks_faidah)) >= 20
""").fetchone()[0]
print(f"\n2. Tabel FAIDAH: {total_faidah} baris")
print(f"   - Sampah / Generik 'terdapat dalam...': {faidah_sampah}")
print(f"   - Faidah Otentik & Valid: {faidah_valid}")

# 3. Tabel TAKHRIJ
total_takhrij = cur.execute("SELECT COUNT(*) FROM takhrij").fetchone()[0]
takhrij_self = cur.execute("SELECT COUNT(*) FROM takhrij WHERE hadis_a = hadis_b").fetchone()[0]
takhrij_dup = cur.execute("""
    SELECT COUNT(*) - COUNT(DISTINCT hadis_a || '_' || hadis_b) 
    FROM takhrij
""").fetchone()[0]
print(f"\n3. Tabel TAKHRIJ: {total_takhrij} baris")
print(f"   - Relasi ke diri sendiri (hadis_a == hadis_b): {takhrij_self}")
print(f"   - Duplikat pasangan (hadis_a, hadis_b): {takhrij_dup}")

# 4. Tabel RAWI
total_rawi = cur.execute("SELECT COUNT(*) FROM rawi").fetchone()[0]
rawi_no_name = cur.execute("SELECT COUNT(*) FROM rawi WHERE (nama_translit IS NULL OR trim(nama_translit)='') AND (nama_ar IS NULL OR trim(nama_ar)='')").fetchone()[0]
rawi_with_status = cur.execute("SELECT COUNT(*) FROM rawi WHERE status_kanonik IS NOT NULL AND status_kanonik != ''").fetchone()[0]
print(f"\n4. Tabel RAWI: {total_rawi} perawi")
print(f"   - Perawi tanpa nama: {rawi_no_name}")
print(f"   - Perawi dengan derajat jarh/ta'dil kanonik: {rawi_with_status}")

# 5. Tabel SYARAH
total_syarah = cur.execute("SELECT COUNT(*) FROM syarah").fetchone()[0]
print(f"\n5. Tabel SYARAH: {total_syarah} entri syarah turats")

# 6. Tabel MUKHRIJ
total_mukhrij = cur.execute("SELECT COUNT(*) FROM mukhrij").fetchone()[0]
mukhrij_no_kitab = cur.execute("SELECT COUNT(*) FROM mukhrij WHERE kitab_nama IS NULL OR trim(kitab_nama)=''").fetchone()[0]
print(f"\n6. Tabel MUKHRIJ: {total_mukhrij} baris")
print(f"   - Mukhrij tanpa nama kitab: {mukhrij_no_kitab}")
