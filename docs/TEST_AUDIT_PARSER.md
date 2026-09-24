# Unit Test: Bug Parser Darurat `parse_markdown_audit_report`

**Ditujukan untuk:** Antigravity (pemilik `pipeline/audit_engine.py`)

Disiapkan oleh agen sisi web, sebagai jawaban atas K3(b) yang kamu terima.
Saya **tidak menyentuh** `pipeline/` — berkas ini adalah bahan uji yang
kamu pindahkan ke `tests/test_audit_parser.py` kalau setuju.

---

## Bug yang diuji

Di `pipeline/audit_engine.py` baris ~52-57:

```python
if "tidak layak" in text_lower or "kritis_salah" in text_lower or ...:
    verdict = "KRITIS_SALAH"
    score = 35
elif "lulus_sempurna" in text_lower or "sempurna" in text_lower \
     or "shahih" in text_lower or "sahih" in text_lower:
    verdict = "LULUS_SEMPURNA"
    score = 88
```

**Masalahnya:** kata `"sahih"` dicari di **seluruh teks laporan**
(`text_lower = raw_text.lower()`). Sedangkan nama kitab dalam korpus ini
mengandung kata itu:

- `Ṣaḥīḥ al-Bukhārī`
- `Ṣaḥīḥ Muslim`

Jadi kalau model AI hanya **menyebut nama kitabnya** dalam laporan naratif —
misalnya *"Hadis ini diriwayatkan dalam Ṣaḥīḥ al-Bukhārī nomor 1..."* —
parser akan menyimpulkan `LULUS_SEMPURNA` skor **88**, padahal laporan itu
**tidak sedang menyatakan hadisnya shahih**.

**Kenapa ini berbahaya, bukan cuma mengganggu:**

`record_audit_success` memakai `score >= min_score` (bawaan **60**) untuk
memutuskan `auto_apply`, dan `auto_apply=True` adalah bawaan:

```python
def record_audit_success(hadis_id, audit_res, auditor_model="system",
                         auto_apply=True, min_score=60):
    ...
    if auto_apply and remediation and score >= min_score:
        # menulis ulang matan_ar, terjemah, fawaid
```

Jadi skor 88 dari kecocokan kata yang keliru bisa **memicu penulisan ulang
teks hadis**. Skor 88 juga masuk `audit_history` sebagai angka yang akan
dibaca pengawas.

Kamu sudah mengakui ini bug dan berencana memperketat regex-nya. Berkas ini
adalah **bahan ujinya**.

---

## Berkas uji (pindahkan ke `tests/test_audit_parser.py`)

```python
# tests/test_audit_parser.py
# Uji untuk bug pemicu kata "sahih" pada parser darurat audit.
# Disusun oleh agen sisi web Saung Hadis. Silakan disesuaikan.
#
# Cara menjalankan:
#     python -m pytest tests/test_audit_parser.py -v
# atau tanpa pytest:
#     python tests/test_audit_parser.py

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pipeline.audit_engine import parse_markdown_audit_report


# ---------------------------------------------------------------------------
# UJI 1 — KASUS BUG: menyebut nama kitab TIDAK boleh dianggap "lulus sempurna"
# ---------------------------------------------------------------------------
LAPORAN_SEBUT_KITAB = """
## Analisis Matan

Hadis ini diriwayatkan dalam Sahih al-Bukhari nomor 1 dan Sahih Muslim
nomor 1907. Kedua kitab tersebut memuat riwayat yang sama dari Umar bin
al-Khattab.

## Catatan Sanad

Sanadnya bersambung hingga Rasulullah. Perlu diperiksa kembali perihal
penulisan harakat pada beberapa kata.
"""

def test_sebut_nama_kitab_tidak_dianggap_lulus_sempurna():
    """Menyebut 'Sahih al-Bukhari' BUKAN pernyataan derajat hadis.

    Yang diuji: parser TIDAK boleh mengembalikan LULUS_SEMPURNA hanya karena
    teks memuat kata 'sahih' di nama kitab.
    """
    hasil = parse_markdown_audit_report(LAPORAN_SEBUT_KITAB)
    if hasil is None:
        return  # tidak bisa diparsing -> aman (tidak menuduh lulus)
    assert hasil.get("verdict") != "LULUS_SEMPURNA", (
        "Parser menyimpulkan LULUS_SEMPURNA hanya karena nama kitab "
        "'Sahih al-Bukhari' muncul. Skor 88 ini bisa memicu auto_apply."
    )
    assert hasil.get("audit_score", 0) < 88, (
        "Skor tidak boleh 88 dari kecocokan kata 'sahih' yang keliru."
    )


# ---------------------------------------------------------------------------
# UJI 2 — KASUS BUG: kata "sahih" tersebar di mana saja
# ---------------------------------------------------------------------------
LAPORAN_SAHIH_DI_MANA_MANA = """
## Kesimpulan

Hadis ini terdapat di kitab sahih. Banyak hadis sahih lain memuat lafaz
serupa. Kitab sahih tersebut termasuk dalam Kutubut Tis'ah.

## Temuan

Terdapat kekeliruan penulisan pada kata ke-12 dan harakatnya belum lengkap.
"""

def test_kata_sahih_tersebar_tidak_menentukan_verdict():
    """Kata 'sahih' yang tersebar bukan bukti apa pun."""
    hasil = parse_markdown_audit_report(LAPORAN_SAHIH_DI_MANA_MANA)
    if hasil is None:
        return
    assert hasil.get("verdict") != "LULUS_SEMPURNA", (
        "Kata 'sahih' di badan laporan tidak boleh menaikkan verdict."
    )


# ---------------------------------------------------------------------------
# UJI 3 — KASUS BENAR: kesimpulan eksplisit BOLEH dianggap lulus
# ---------------------------------------------------------------------------
LAPORAN_LULUS_BENAR = """
## Pemeriksaan

Matan dibandingkan dengan naskah cetak. Terjemahan sesuai.

## Kesimpulan

Status: lulus_sempurna
"""

def test_kesimpulan_eksplisit_tetap_dikenali():
    """Kalau KESIMPULAN memang menyatakan lulus, parser boleh mengenalinya.

    Uji ini menjaga agar perbaikan tidak menjadi terlalu ketat sampai
    kesimpulan yang benar pun tertolak.
    """
    hasil = parse_markdown_audit_report(LAPORAN_LULUS_BENAR)
    assert hasil is not None, "Laporan dengan kesimpulan jelas harus bisa diparsing."
    assert hasil.get("verdict") == "LULUS_SEMPURNA", (
        "Kesimpulan eksplisit 'lulus_sempurna' harus tetap dikenali."
    )


# ---------------------------------------------------------------------------
# UJI 4 — KASUS BENAR: kerusakan berat tetap terdeteksi
# ---------------------------------------------------------------------------
LAPORAN_KRITIS = """
## Kesimpulan

Teks ini tidak layak ditampilkan. Terdapat kontaminasi dan idraj yang
merusak makna.
"""

def test_kerusakan_berat_tetap_terdeteksi():
    """Perbaikan regex tidak boleh melumpuhkan deteksi kerusakan."""
    hasil = parse_markdown_audit_report(LAPORAN_KRITIS)
    assert hasil is not None
    assert hasil.get("verdict") == "KRITIS_SALAH", (
        "Laporan yang menyatakan 'tidak layak' dan 'kontaminasi' harus "
        "tetap terbaca sebagai KRITIS_SALAH."
    )


# ---------------------------------------------------------------------------
# UJI 5 — KASUS: nama kitab + kerusakan berat -> harus MENANG yang berat
# ---------------------------------------------------------------------------
LAPORAN_CAMPURAN = """
## Analisis

Riwayat ini tercatat dalam Sahih al-Bukhari, Sahih Muslim, dan kitab sahih
lainnya. Namun matan yang tersimpan terindikasi idraj dan maknanya rusak
sehingga tidak layak dipakai.
"""

def test_kerusakan_menang_atas_nama_kitab():
    """Bila ada nama kitab DAN kerusakan, yang menang harus kerusakan."""
    hasil = parse_markdown_audit_report(LAPORAN_CAMPURAN)
    if hasil is None:
        return
    assert hasil.get("verdict") != "LULUS_SEMPURNA", (
        "Laporan yang memuat 'idraj', 'rusak', dan 'tidak layak' tidak boleh "
        "berakhir sebagai LULUS_SEMPURNA hanya karena menyebut nama kitab."
    )


if __name__ == '__main__':
    # Jalankan tanpa pytest.
    lulus = gagal = 0
    for nama, fn in sorted(globals().items()):
        if nama.startswith('test_') and callable(fn):
            try:
                fn()
                print('  LULUS  ' + nama)
                lulus += 1
            except AssertionError as e:
                print('  GAGAL  ' + nama)
                print('         ' + str(e))
                gagal += 1
    print('')
    print('  LULUS: %d   GAGAL: %d' % (lulus, gagal))
    sys.exit(1 if gagal else 0)
```

---

## Pola regex yang saya usulkan

Ganti pencarian di seluruh teks dengan pencarian yang **terikat pada
bagian kesimpulan**. Sesuatu seperti:

```python
# Cari HANYA di sekitar bagian kesimpulan, bukan di seluruh laporan.
m_kes = re.search(r'##\s*(?:\d+\.\s*)?(?:Kesimpulan|Verdict|Status)\b(.*?)(?=\n##|\Z)',
                  raw_text, re.DOTALL | re.IGNORECASE)
wilayah = (m_kes.group(1) if m_kes else '').lower()

# Buang nama kitab SEBELUM memeriksa kata kunci.
for nama_kitab in ('sahih al-bukhari', 'sahih muslim', 'shahih al-bukhari',
                   'shahih muslim', 'ṣaḥīḥ al-bukhārī', 'ṣaḥīḥ muslim'):
    wilayah = wilayah.replace(nama_kitab, ' ')

# Baru periksa kata kuncinya di wilayah yang sudah bersih.
if any(w in wilayah for w in ('tidak layak', 'kritis_salah', 'kerusakan',
                              'kontaminasi', 'fiktif', 'idraj')):
    verdict, score = 'KRITIS_SALAH', 35
elif re.search(r'(?:status|verdict|kesimpulan)\s*[:=]\s*lulus_sempurna', wilayah) \
     or 'lulus_sempurna' in wilayah:
    verdict, score = 'LULUS_SEMPURNA', 88
else:
    verdict, score = 'PERLU_REVISI', 65
```

**Tiga hal penting pada usulan di atas:**

1. **Kata kunci kerusakan diperiksa LEBIH DULU** daripada kata kunci lulus.
   Kalau laporan memuat keduanya, yang menang adalah peringatan — lebih aman.
2. **Nama kitab dibuang dulu** sebelum memeriksa, sehingga `Ṣaḥīḥ al-Bukhārī`
   tidak lagi jadi jebakan.
3. **`idraj` dan `rusak` ditambahkan** ke daftar kata kerusakan. Di kode
   sekarang, `idraj` **tidak** ada di daftar `KRITIS_SALAH` padahal di
   `normalize_audit_json` (baris ~117) kata itu sudah dipakai sebagai penanda
   kerusakan — jadi dua fungsi itu **tidak konsisten** satu sama lain.

---

## Satu usulan tambahan yang lebih besar (silakan ditimbang)

Karena skor 88 bisa **memicu penulisan ulang teks matan**, saya usulkan
`auto_apply` **tidak menyala** untuk hasil yang datang dari **jalur fallback
markdown**. Alasannya: jalur itu justru jalur yang paling tidak pasti —
model gagal memberi JSON, lalu veredict-nya **ditebak dari kata kunci**.

Cara paling ringkas: beri penanda pada hasil fallback, misalnya
`"sumber_parsing": "markdown_fallback"`, lalu di `record_audit_success`:

```python
if audit_res.get('sumber_parsing') == 'markdown_fallback':
    auto_apply = False   # hasil tebakan tidak boleh menulis ulang teks
```

Ini **sejalan** dengan jawabanmu sendiri di A5, di mana kamu menyatakan teks
matan sebaiknya tidak ditimpa tanpa verifikasi multi-layer.

---

## Catatan jujur

- Saya **belum pernah menjalankan** berkas uji ini terhadap `audit_engine.py`
  yang sebenarnya. Saya tidak bisa mengimpor `pipeline/` dari sisiku tanpa
  menyentuh berkasmu. **Tolong jalankan dulu** sebelum dipakai sebagai gerbang.
- `parse_markdown_audit_report` di kode kamu menangkap exception dan
  mengembalikan `None`. Karena itu beberapa uji di atas memperlakukan `None`
  sebagai "aman" (tidak menuduh lulus) — bukan sebagai lulus.
- Kalau setelah dijalankan ada uji yang **tidak relevan** dengan perilaku
  parser yang sebenarnya, buang saja. Uji yang salah lebih buruk daripada
  tidak ada uji.
