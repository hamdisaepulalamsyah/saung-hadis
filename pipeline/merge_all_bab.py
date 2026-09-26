import sys, json, os, sqlite3
sys.stdout.reconfigure(encoding='utf-8')

ETALASE_BAB = 'etalase/bab.json'
DATA_ETALASE_BAB = 'data/etalase/bab.json'
EXTRACTED_5 = 'scratch/extracted_5_bab.json'
DB_PATH = 'data/saung_master.db'

print("1. Membaca bab.json yang sudah ada...")
with open(ETALASE_BAB, 'r', encoding='utf-8') as f:
    existing_bab = json.load(f)

print("   Kitab yang sudah ada:", list(existing_bab.keys()))
for k, v in existing_bab.items():
    print(f"     - {k}: {len(v)} hadis")

print("\n2. Membaca 5 kitab baru dari hasil ekstraksi Syamilah...")
with open(EXTRACTED_5, 'r', encoding='utf-8-sig') as f:
    new_5 = json.load(f)

print("   Kitab baru:", list(new_5.keys()))
for k, v in new_5.items():
    print(f"     + {k}: {len(v)} hadis")

# Gabungkan ke dalam satu dictionary
merged_bab = {}
# Urutan kitab Kutubut Tis'ah yang rapi
ordered_keys = [
    'bukhari',
    'muslim',
    'tirmidhi',
    'abi_dawud',
    'an_nasai',
    'ibn_majah',
    'malik',
    'ahmad',
    'darimi'
]

for k in ordered_keys:
    if k in existing_bab:
        merged_bab[k] = existing_bab[k]
    elif k in new_5:
        merged_bab[k] = new_5[k]
    else:
        print(f"   [WARNING] Kitab {k} tidak ditemukan!")

print("\n3. Menyimpan bab lengkap 9 kitab ke etalase...")
for target_path in [ETALASE_BAB, DATA_ETALASE_BAB]:
    os.makedirs(os.path.dirname(target_path), exist_ok=True)
    with open(target_path, 'w', encoding='utf-8') as f:
        json.dump(merged_bab, f, ensure_ascii=False, indent=2)
    sz = os.path.getsize(target_path)
    print(f"   -> Berhasil ditulis ke {target_path} ({sz:,} bytes / {sz/(1024*1024):.2f} MB)")

print("\n4. Mengupdate tabel `bab` di SQLite master (data/saung_master.db)...")
conn = sqlite3.connect(DB_PATH)
cur = conn.cursor()

# Cek jumlah bab saat ini
cur.execute("SELECT kitab_kode, COUNT(*) FROM bab GROUP BY kitab_kode")
print("   Kondisi tabel bab sebelum update:")
for r in cur.fetchall():
    print(f"     - {r[0]}: {r[1]} baris")

inserted_total = 0
for k in ['abi_dawud', 'ibn_majah', 'malik', 'ahmad', 'darimi']:
    entries = new_5.get(k, {})
    # Hapus data lama untuk kitab ini jika ada
    cur.execute("DELETE FROM bab WHERE kitab_kode=?", (k,))
    
    rows_to_insert = []
    for hno, item in entries.items():
        rows_to_insert.append((
            k,
            int(hno) if hno.isdigit() else hno,
            item.get('kitab_bab', ''),
            item.get('bab', ''),
            'Maktabah Syamilah (Turats Asli)'
        ))
    
    cur.executemany("""
        INSERT INTO bab (kitab_kode, nomor, kitab_bab, bab, sumber)
        VALUES (?, ?, ?, ?, ?)
    """, rows_to_insert)
    inserted_total += len(rows_to_insert)
    print(f"     + Inserted {len(rows_to_insert)} baris untuk {k}")

conn.commit()

# Verifikasi total setelah update
cur.execute("SELECT kitab_kode, COUNT(*) FROM bab GROUP BY kitab_kode")
print("\n   Kondisi tabel bab setelah update (100% Kutubut Tis'ah):")
total_all = 0
for r in cur.fetchall():
    print(f"     ✓ {r[0]:15}: {r[1]:6} baris")
    total_all += r[1]
print(f"   Total baris bab di master DB: {total_all:,} baris!")

conn.close()
print("\nSelesai! 100% Bab Tematik Kutubut Tis'ah sukses terintegrasi!")
