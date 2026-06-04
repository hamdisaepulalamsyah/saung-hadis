import json
import os
import google.generativeai as genai

# 1. Konfigurasi Kunci API Gemini Anda
# Dapatkan API Key gratis di Google AI Studio (https://aistudio.google.com)
GOOGLE_API_KEY = "AQ.Ab8RN6Jc0Q7efVV1JFG_dFsa5UhKMmZWATOlyX-T10cczn3P6w"
genai.configure(api_key=GOOGLE_API_KEY)

def proses_hadis_dengan_ai(raw_text):
    prompt = f"""
    Kamu adalah seorang pakar Ilmu Takhrij Hadis dan ahli arsitektur data.
    Tugasmu adalah menganalisis teks hadis mentah di bawah ini, lalu mengubahnya menjadi objek JSON dengan tingkat keakuratan ilmiah 100%.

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
      "sources": ["Nama Kitab No. XX"],
      "sanad": [
        {{ "name_ar": "الرسول محمد ﷺ", "name_translit": "al-Rasūl Muḥammad ﷺ", "role": "Muballigh Al-Wahyu", "status": "ma'shum" }},
        {{ "name_ar": "Nama Arab perawi...", "name_translit": "Transliterasi nama...", "role": "Tabi'in/Sahabat/dll...", "status": "tsiqah/sahabat/dll..." }}
      ],
      "hukum_detail": "Penjelasan detail kesepakatan ulama tentang status hadis ini...",
      "ulama": [
        {{ "n": "Nama Kritikus Ulama (misal: al-Albani)", "v": "Penilaian derajat...", "s": "sahih/hasan/dhaif" }}
      ],
      "mukhrij": [
        {{ "n_ar": "صَحِيحُ البُخَارِيِّ", "n_translit": "Ṣaḥīḥ al-Bukhārī", "b_ar": "كِتَابُ...", "b_translit": "Translit Bab...", "b": "Terjemah Bab", "no": "Nomor hadis", "url": "Link Dorar/sumber" }}
      ]
    }}

    TEKS HADIS MENTAH YANG HARUS DIPROSES:
    {raw_text}
    """
    
    # Menggunakan gemini-2.5-flash untuk kecepatan dan efisiensi biaya
    model = genai.GenerativeModel('gemini-2.5-flash')
    response = model.generate_content(prompt)
    
    text_result = response.text.strip()
    # Bersihkan jika AI secara tidak sengaja mengembalikan blok markdown ```json
    if text_result.startswith("```"):
        text_result = text_result.split("```")[1]
        if text_result.startswith("json"):
            text_result = text_result[4:]
    
    return json.loads(text_result.strip())

def main():
    if not os.path.exists("hadis_mentah.txt"):
        # Jika file belum ada, buatkan file kosong sebagai template
        with open("hadis_mentah.txt", "w", encoding="utf-8") as f:
            f.write("TEMPELKAN_HADIS_MENTAH_DI_SINI\n---\nHADIS_KEDUA_DI_SINI")
        print("Template 'hadis_mentah.txt' berhasil dibuat. Silakan buka file tersebut dan tempel hadis Anda di sana.")
        return

    # Baca file mentah
    with open("hadis_mentah.txt", "r", encoding="utf-8") as f:
        content = f.read()
    
    if "TEMPELKAN_HADIS_MENTAH_DI_SINI" in content:
        print("Error: Silakan isi terlebih dahulu file 'hadis_mentah.txt' dengan data hadis ril Anda.")
        return

    # Pisahkan hadis berdasarkan tanda ---
    raw_hadiths = [h.strip() for h in content.split("---") if h.strip()]
    print(f"Mendeteksi {len(raw_hadiths)} hadis untuk diproses...")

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

    # Tentukan ID terakhir agar tidak bentrok
    next_id = max([h["id"] for h in database]) + 1 if database else 1

    # Proses satu per satu secara otomatis
    success_count = 0
    for i, raw_text in enumerate(raw_hadiths):
        print(f"Memproses hadis ke-{i+1}...")
        try:
            hadis_json = proses_hadis_dengan_ai(raw_text)
            hadis_json["id"] = next_id
            database.append(hadis_json)
            next_id += 1
            success_count += 1
            print("Sukses!")
        except Exception as e:
            print(f"Gagal memproses hadis ke-{i+1}. Error: {e}")

    # Simpan hasil akhir ke file JSON
    with open(db_file, "w", encoding="utf-8") as f:
        json.dump(database, f, indent=2, ensure_ascii=False)
        
    print(f"\nSelesai! Berhasil memproses {success_count} hadis baru.")
    print(f"Database sekarang berisi total {len(database)} hadis di '{db_file}'.")

if __name__ == "__main__":
    main()
