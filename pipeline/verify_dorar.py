#!/usr/bin/env python3
# =============================================================================
# verify_dorar.py — [DINONAKTIFKAN PERMANEN]
#
# KEBIJAKAN HAK CIPTA & INTEGRITAS SUMBER SAUNG HADIS:
# Pengambilan isi/database secara otomatis (scraping masif) dari platform
# modern seperti Dorar.net, alminasa.ai, atau platform kompilasi sejenis
# DILARANG KERAS tanpa izin resmi tertulis dari pihak penyusun platform.
#
# Seluruh konten ilmiah (Syarah, Faidah, Hukum, dan Sanad) wajib bersumber
# dari:
# 1. Karya orisinal domain publik ulama terdahulu (penulis wafat ratusan
#    tahun lalu) melalui korpus terbuka sah (Al-Maktaba Al-Syamilah, OpenITI)
# 2. File teks yang disediakan / diunggah langsung oleh pemilik project
# 3. Pintu masuk satu-satunya: pipeline/import_data.py
# =============================================================================
import sys

def main():
    print("""
=============================================================================
[PERINGATAN HAK CIPTA & ATURAN SUMBER SAUNG HADIS]
Scraper otomatis ke website Dorar.net / Alminasa dinonaktifkan secara permanen.

Menyalin database terkurasi milik platform modern tanpa izin berisiko
melanggar hak cipta dan ketentuan layanan platform terkait.

Gunakan pipeline/import_data.py untuk mengimpor file korpus sah (Al-Maktaba
Al-Syamilah, OpenITI, atau file naskah turats pribadi yang Bos sediakan).
=============================================================================
""")
    sys.exit(0)

if __name__ == '__main__':
    main()
