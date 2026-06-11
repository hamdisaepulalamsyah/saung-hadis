import json
import os
import urllib.request
import urllib.parse
import time
import google.generativeai as genai
import subprocess

# 1. Konfigurasi Kunci API Gemini Anda
# Dapatkan API Key gratis di Google AI Studio (https://aistudio.google.com)
GOOGLE_API_KEY = "AQ.Ab8RN6Jc0Q7efVV1JFG_dFsa5UhKMmZWATOlyX-T10cczn3P6w"
genai.configure(api_key=GOOGLE_API_KEY)

CACHED_CDN_HADITHS = None

FAWAZ_BOOK_MAP = {
    'bukhari': 'bukhari',
    'muslim': 'muslim',
    'tirmidzi': 'tirmidhi',
    'nasai': 'nasai',
    'abudaud': 'abudawud',
    'ibnumajah': 'ibnmajah',
    'ahmad': 'ahmad',
    'darimi': 'darimi',
    'malik': 'malik'
}

def download_file(url, dest_path):
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'
    }
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=15) as response:
        with open(dest_path, 'wb') as f:
            f.write(response.read())

def ensure_fawaz_data(book):
    fawaz_book = FAWAZ_BOOK_MAP.get(book, book)
    ind_path = os.path.join(os.path.dirname(__file__), f"temp_fawaz_{fawaz_book}_ind.json")
    ara_path = os.path.join(os.path.dirname(__file__), f"temp_fawaz_{fawaz_book}_ara.json")
    
    try:
        if not os.path.exists(ind_path):
            urls = [
                f"https://cdn.jsdelivr.net/gh/fawazahmed0/hadith-api@1/editions/ind-{fawaz_book}.json",
                f"https://raw.githubusercontent.com/fawazahmed0/hadith-api/1/editions/ind-{fawaz_book}.json"
            ]
            success = False
            for url in urls:
                try:
                    print(f"[CDN] Mengunduh database terjemahan Bahasa Indonesia untuk {fawaz_book} dari {url}...")
                    download_file(url, ind_path)
                    success = True
                    break
                except Exception as e:
                    print(f"[CDN Peringatan] Gagal mengunduh dari {url}: {e}")
            if not success:
                raise Exception("Semua URL CDN terjemahan Bahasa Indonesia gagal.")
                
        if not os.path.exists(ara_path):
            urls = [
                f"https://cdn.jsdelivr.net/gh/fawazahmed0/hadith-api@1/editions/ara-{fawaz_book}.json",
                f"https://raw.githubusercontent.com/fawazahmed0/hadith-api/1/editions/ara-{fawaz_book}.json"
            ]
            success = False
            for url in urls:
                try:
                    print(f"[CDN] Mengunduh database teks Arab untuk {fawaz_book} dari {url}...")
                    download_file(url, ara_path)
                    success = True
                    break
                except Exception as e:
                    print(f"[CDN Peringatan] Gagal mengunduh dari {url}: {e}")
            if not success:
                raise Exception("Semua URL CDN teks Arab gagal.")
                
        with open(ind_path, "r", encoding="utf-8") as f:
            ind_data = json.load(f)
        with open(ara_path, "r", encoding="utf-8") as f:
            ara_data = json.load(f)
            
        mapped_hadiths = []
        len_hadiths = min(len(ind_data["hadiths"]), len(ara_data["hadiths"]))
        for i in range(len_hadiths):
            ind_h = ind_data["hadiths"][i]
            ara_h = ara_data["hadiths"][i]
            mapped_hadiths.append({
                "number": ind_h.get("hadithnumber") or (i + 1),
                "arab": ara_h["text"],
                "id": ind_h["text"]
            })
            
        return {
            "available": len_hadiths,
            "name": ind_data.get("metadata", {}).get("name") or book,
            "hadiths": mapped_hadiths
        }
    except Exception as e:
        print(f"[CDN Error] Gagal memproses data dari CDN: {e}")
        return None

def fallback_to_cdn(book, start, end):
    global CACHED_CDN_HADITHS
    if CACHED_CDN_HADITHS is not None:
        slice_hadiths = [h for h in CACHED_CDN_HADITHS if start <= h["number"] <= end]
        return slice_hadiths
        
    print(f"[Offline Fallback] Mencoba memuat hadis dari CDN untuk rentang {start}-{end}...")
    fawaz_data = ensure_fawaz_data(book)
    if fawaz_data:
        CACHED_CDN_HADITHS = fawaz_data["hadiths"]
        print(f"[CDN] Berhasil memuat {fawaz_data['available']} hadis untuk {fawaz_data['name']}.")
        slice_hadiths = [h for h in CACHED_CDN_HADITHS if start <= h["number"] <= end]
        return slice_hadiths
    return None

def fetch_hadiths_from_api(book, start, end):
    url = f"https://api.hadith.gading.dev/books/{book}?range={start}-{end}"
    print(f"Mengunduh data hadis dari API: {url}")
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
    }
    req = urllib.request.Request(url, headers=headers)
    
    try:
        with urllib.request.urlopen(req, timeout=10) as response:
            if response.status == 200:
                raw_data = json.loads(response.read().decode('utf-8'))
                if raw_data.get("code") == 200:
                    return raw_data["data"]["hadiths"]
                else:
                    print(f"API Error: {raw_data.get('message')}")
            else:
                print(f"HTTP Error: Status {response.status}")
    except Exception as e:
        print(f"Gagal menghubungi API Hadis: {e}")
        
    return fallback_to_cdn(book, start, end)

def proses_hadis_dengan_ai(book_title, num, arab_text, id_text):
    import re
    prompt = f"""
    Kamu adalah seorang pakar Ilmu Takhrij Hadis dan ahli arsitektur data.
    Tugasmu adalah menganalisis teks hadis mentah dari kitab {book_title} No. {num} di bawah ini, lalu mengubahnya menjadi objek JSON dengan tingkat keakuratan ilmiah 100%.

    Aturan Analisis & Validasi:
    1. Ekstrak jalur transmisi sanad (narrator chain) secara lengkap dari matan/hadis tersebut. Urutkan dari Nabi Muhammad ﷺ (ma'shum) hingga ke Mukhrij terakhir (imam).
    2. Tentukan status Jarh wa Ta'dil untuk setiap perawi (ma'shum/sahabat/tsiqah/shaduq/dhaif/imam) berdasarkan konsensus ulama klasik.
    3. Cantumkan nama kitab dan nomor hadis yang divalidasi langsung ke pangkalan data takhrij.
    4. Format hasil harus berupa JSON murni sesuai schema contoh berikut tanpa backticks (```) atau teks tambahan lain:

    SCHEMA CONTOH JSON:
    {{
      "arabic": "Teks Arab lengkap dengan syakal/harakat...",
      "terjemah": "Terjemahan bahasa Indonesia resmi...",
      "status": "sahih atau hasan atau dhaif atau maudu",
      "rawi_awal": "Nama Sahabat periwayat pertama (misal: Anas bin Malik رضي الله عنه)...",
      "sources": ["{book_title} No. {num}"],
      "sanad": [
        {{ "name_ar": "الرسول محمد ﷺ", "name_translit": "al-Rasūl Muḥammad ﷺ", "role": "Muballigh Al-Wahyu", "status": "ma'shum" }},
        {{ "name_ar": "Nama Arab perawi...", "name_translit": "Transliterasi nama...", "role": "Tabi'in/Sahabat/dll...", "status": "tsiqah/sahabat/dll..." }}
      ],
      "hukum_detail": "Penjelasan detail kesepakatan ulama tentang status hadis ini...",
      "ulama": [
        {{ "n": "Nama Kritikus Ulama (misal: al-Albani)", "v": "Penilaian derajat...", "s": "sahih/hasan/dhaif" }}
      ],
      "mukhrij": [
        {{ "n_ar": "Nama kitab mukhrij Arab", "n_translit": "Translit kitab mukhrij", "b_ar": "Bab Arab", "b_translit": "Translit Bab", "b": "Terjemah Bab", "no": "{num}", "url": "https://dorar.net" }}
      ]
    }}

    DATA HADIS YANG HARUS DIPROSES:
    Teks Arab: {arab_text}
    Teks Terjemah: {id_text}
    """
    
    model = genai.GenerativeModel('gemini-2.5-flash')
    
    max_retries = 5
    base_delay = 5  # Mulai dengan 5 detik jika tidak terdeteksi waktu khusus
    
    for attempt in range(max_retries):
        try:
            response = model.generate_content(prompt)
            text_result = response.text.strip()
            if text_result.startswith("```"):
                text_result = text_result.split("```")[1]
                if text_result.startswith("json"):
                    text_result = text_result[4:]
            
            return json.loads(text_result.strip())
            
        except Exception as e:
            err_msg = str(e)
            # Periksa apakah ini galat batas kuota (429)
            if "429" in err_msg or "ResourceExhausted" in err_msg or "quota" in err_msg.lower():
                wait_time = base_delay * (2 ** attempt)  # Exponential backoff
                
                # Coba cari informasi detik spesifik untuk menunggu
                match = re.search(r"retry in ([\d\.]+)\s*s", err_msg)
                if match:
                    try:
                        wait_time = float(match.group(1)) + 2.0  # Tambahkan buffer keamanan 2 detik
                    except ValueError:
                        pass
                else:
                    match_sec = re.search(r"seconds:\s*(\d+)", err_msg)
                    if match_sec:
                        try:
                            wait_time = float(match_sec.group(1)) + 2.0
                        except ValueError:
                            pass
                
                print(f"\n[RATE LIMIT] Batas kuota Gemini terlampaui. Menunggu {wait_time:.1f} detik sebelum mencoba kembali (Percobaan {attempt + 1}/{max_retries})...")
                time.sleep(wait_time)
            else:
                # Jika galat tipe lain, langsung lempar kembali
                raise e
                
    raise Exception(f"Gagal memproses {book_title} No. {num} setelah beberapa kali percobaan karena batas kuota terlampaui.")

def main():
    print("=== AUTO TAKHRIJ HADIS API ===")
    print("Buku yang tersedia: bukhari, muslim, tirmidzi, nasai, abudaud, ibnumajah, ahmad, darimi, malik\n")
    
    book = input("Masukkan nama buku (contoh: bukhari): ").strip().lower()
    start = input("Masukkan nomor awal hadis (contoh: 1): ").strip()
    end = input("Masukkan nomor akhir hadis (contoh: 5): ").strip()
    
    if not book or not start or not end:
        print("Error: Input tidak boleh kosong.")
        return
        
    try:
        start_num = int(start)
        end_num = int(end)
    except ValueError:
        print("Error: Nomor awal dan akhir harus berupa angka.")
        return

    # Tarik data dari API
    raw_hadiths = fetch_hadiths_from_api(book, start_num, end_num)
    if not raw_hadiths:
        print("Gagal mengambil data dari API. Periksa nama buku atau nomor range.")
        return

    print(f"Berhasil mengunduh {len(raw_hadiths)} hadis mentah.")

    # Load database lama jika ada
    db_file = "hadis_db.json"
    if os.path.exists(db_file):
        with open(db_file, "r", encoding="utf-8") as f:
            try:
                database = json.load(f)
            except:
                database = []
    else:
        database = []

    # Tentukan ID terakhir
    next_id = max([h["id"] for h in database]) + 1 if database else 1

    success_count = 0
    book_title = book.capitalize()
    
    # Loop untuk proses secara otomatis
    for item in raw_hadiths:
        num = item["number"]
        arab_text = item["arab"]
        id_text = item["id"]
        
        # Cek jika hadis dari buku & nomor yang sama sudah ada di database untuk mencegah duplikasi
        source_key = f"{book_title} No. {num}"
        exists = any(source_key in h.get("sources", []) for h in database)
        if exists:
            print(f"Skip: Hadis {source_key} sudah ada di database.")
            continue
            
        print(f"\nMemproses {source_key}...")
        try:
            hadis_json = proses_hadis_dengan_ai(book_title, num, arab_text, id_text)
            hadis_json["id"] = next_id
            database.append(hadis_json)
            next_id += 1
            success_count += 1
            print("Sukses!")
            # Tambahkan delay kecil agar mematuhi batas kuota API Gemini gratis
            time.sleep(2)
        except Exception as e:
            print(f"Gagal memproses {source_key}. Error: {e}")

    # Simpan hasil akhir ke json
    with open(db_file, "w", encoding="utf-8") as f:
        json.dump(database, f, indent=2, ensure_ascii=False)
        
    # Simpan juga ke js untuk bypass CORS di file:// protocol
    js_file = "hadis_db.js"
    try:
        with open(js_file, "w", encoding="utf-8") as f:
            f.write(f"const DYNAMIC_HADIS_DB = {json.dumps(database, indent=2, ensure_ascii=False)};")
        print(f"Berhasil menyinkronkan data ke berkas '{js_file}' untuk akses lokal.")
    except Exception as e:
        print(f"Gagal menyinkronkan data ke berkas '{js_file}'. Error: {e}")
        
    print(f"\nSelesai! Berhasil mengimpor {success_count} hadis baru ke '{db_file}'.")
    print(f"Total data hadis di database saat ini: {len(database)}")

    # Sinkronisasi otomatis ke GitHub jika ada hadis baru yang diimpor
    if success_count > 0:
        print("\n[OTOMATIS] Mendeteksi data hadis baru. Melakukan sinkronisasi ke GitHub...")
        try:
            # 1. git add hadis_db.json hadis_db.js
            print("Staging data...")
            subprocess.run(["git", "add", "hadis_db.json", "hadis_db.js"], check=True)
            
            # 2. git commit
            commit_msg = f"data: auto-import {success_count} new hadiths ({book_title} No. {start_num}-{end_num})"
            print(f"Membuat commit: {commit_msg}")
            subprocess.run(["git", "commit", "-m", commit_msg], check=True)
            
            # 3. git push origin main
            print("Mengunggah (push) data ke GitHub...")
            subprocess.run(["git", "push", "origin", "main"], check=True)
            
            print("[OTOMATIS] Sinkronisasi GitHub berhasil! Web daring akan terupdate dalam 1-2 menit.")
        except subprocess.CalledProcessError as e:
            print(f"[OTOMATIS] Gagal melakukan sinkronisasi Git otomatis: {e}")
        except Exception as e:
            print(f"[OTOMATIS] Terjadi error: {e}")

if __name__ == "__main__":
    main()
