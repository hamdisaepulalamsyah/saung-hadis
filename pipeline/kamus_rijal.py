#!/usr/bin/env python3
# =============================================================================
# pipeline/kamus_rijal.py — kamus nama perawi dari Tahdzib al-Kamal (al-Mizzi)
#
# FUNGSI: menyediakan JURI OBJEKTIF untuk ejaan nama rawi. Bukan AI, bukan
# tebakan: bentuk yang benar = bentuk yang benar-benar dipakai al-Mizzi di
# kepala entri biografinya.
#
# Sumber: OpenITI/0750AH, URI 0742Mizzi.TahdhibKamal (domain publik, w. 742 H).
# Asal-usul lengkap + lisensi dicatat di tabel `log` (aturan repo #1d).
#
# BACA-SAJA: modul ini tidak menulis apa pun ke DB.
# =============================================================================
import json
import os
import re
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KAMUS_DIR = os.path.join(ROOT, 'data', 'sumber_kamus')

# Beberapa kamus rijal (OpenITI). Semua dipakai bersama supaya bentuk nama yang
# benar punya lebih banyak bukti — makin banyak kamus sepakat, makin aman.
#   - Tahdzib al-Kamal (al-Mizzi, w. 742 H)  : kamus utama, 6.380 entri
#   - Mizan al-I'tidal (adh-Dhahabi, w. 748 H): fokus perawi yang dikritik
KAMUS_DAFTAR = [
    {'berkas': '0742Mizzi.TahdhibKamal.JK000144-ara1',
     'kitab': 'Tahdhib al-Kamal (al-Mizzi)',
     # Kepala entri Tahdzib:  "# |135 - م د : أبان بن تغلب الربعي ، أبو سعد"
     'pola_kepala': r'^#\s*\|\s*(\d+)\s*-\s*[^:]{0,20}?\s*:\s*(.+)$'},
    {'berkas': '0748Dhahabi.MizanIctidal.ShamAY0034601BK1-ara1',
     'kitab': "Mizan al-I'tidal (adh-Dhahabi)",
     # Kepala entri Mizan biasanya angka entri lalu nama: lihat _muat() utk pola.
     'pola_kepala': None},
    {'berkas': '0748Dhahabi.Kashif.Shamela0002171-ara1',
     'kitab': 'al-Kashif (adh-Dhahabi)',
     # Kepala entri al-Kashif:  "### | 2- " lalu baris berikutnya "# <nama>"
     'pola_kepala': r'^### \|\s*(\d+)\s*-\s*$\n#\s*([\u0600-\u06FF][^\n]{2,90})'},
]
KAMUS_FILE = KAMUS_DAFTAR[0]['berkas']   # dipertahankan utk kompatibilitas

RE_HARAKAT = re.compile(r'[\u064B-\u0652\u0653-\u065F\u0670\u0640\u06D6-\u06ED]')
RE_ALEF_HAMZAH = re.compile(r'[\u0623\u0625\u0622\u0671]')
RE_BUKAN_ARAB = re.compile(r'[^\u0600-\u06FF\s]')
RE_SPASI = re.compile(r'\s+')

# Kepala entri Tahdzib:  "# |135 - م د : أبان بن تغلب الربعي ، أبو سعد"
POLA_KEPALA = re.compile(r'^#\s*\|\s*(\d+)\s*-\s*[^:]{0,20}?\s*:\s*(.+)$', re.M)
# Kepala entri Mizan al-I'tidal. Bentuk nyata bervariasi:
#   "# 1 [ 2151 ] - ابان بن اسحاق ..."      "# 3 - ابان بن جبلة الكوفي ..."
#   "# 10465 ( 890 ) أم عمر بنت حسان ..."
# Pola menangkap nomor entri, membuang penanda '[ ... ]' / '( ... )', lalu nama.
POLA_KEPALA_MIZAN = re.compile(
    r'^#\s*(?:[^\u0600-\u06FF\n#]{0,6}?)?(\d+)\s*'
    r'(?:[\[(][^\])]{0,12}[\])]\s*)?'
    r'[-–]?\s*'
    r'([\u0600-\u06FF][^\n#]{2,100})$', re.M)


def norm(teks):
    """Normalisasi untuk perbandingan: harakat & tanda baca dibuang, alef
    ber-hamzah jadi alef, ta-marbuta (ة) jadi ha (ه) supaya sama dengan
    penulisan di DB."""
    s = RE_HARAKAT.sub('', teks or '')
    s = RE_ALEF_HAMZAH.sub('\u0627', s)
    s = s.replace('\u0629', '\u0647')
    s = RE_BUKAN_ARAB.sub(' ', s)
    return RE_SPASI.sub(' ', s).strip()


def konsonan(kata):
    """Buang vokal panjang supaya bentuk rusak & benar bisa disandingkan.

    PENTING: `و` dan `ي` hanya dibuang kalau BUKAN di awal kata. Di awal kata
    keduanya huruf konsonan (waw/ya, mis. 'وجراه' = Wa-Ujrah, 'يحيا' = Yahya),
    bukan vokal panjang. Percobaan membuang semuanya membuat 'وجراه' -> 'جره'
    sehingga bertabrakan dengan 'عروه' -> 'عره' (nama berbeda) -> koreksi salah.
    """
    k = re.sub(r'[اوي]', '', kata)
    if kata and kata[0] in 'وي':
        # pertahankan huruf awal yang sebenarnya konsonan
        return kata[0] + k
    return k


# Kelas huruf yang sering TERTUKAR pada tulisah tanpa harakat / salah ketik.
# Dipakai HANYA untuk MENCARI kandidat (bukan menerima hasil) — supaya
# 'هامزاه' (dgn ه) bisa menemukan 'حمزة' (dgn ح).
#
# DUA PELAJARAN dari percobaan (keduanya dibuktikan dengan mata):
#   1. Satu huruf hanya boleh masuk SATU kelas. Kalau tidak, peta bertabrakan
#      dan kunci tidak pernah bertemu.
#   2. JANGAN menumpuk banyak kelas. Tiap kelas menambah tabrakan, dan
#      gabungannya menyatukan nama yang sebenarnya berbeda:
#        'بلخ' (Balkh)   -> 'بله' = 'ابلاه' (Ablah)   SALAH
#        'وعروه'('Urwah) -> 'وجره' = 'وجراه'('Ujrah)  SALAH
#      Jadi kelas dibatasi ke yang benar-benar dibutuhkan (keluarga ha/kha).
#      Sisanya sengaja TIDAK dipakai sampai ada bukti bahwa memang perlu.
KELAS_HURUF = [
    'هحخ',   # ha / ha-besar / kha — keluarga bentuk paling mirip tanpa harakat
    'تة',    # ta / ta-marbuta (sering tertukar di akhir kata)
]
_PETA_KELAS = {}
for _kelas in KELAS_HURUF:
    _wakil = _kelas[0]
    for _h in _kelas:
        _PETA_KELAS[_h] = _wakil


def konsonan_luas(kata):
    """Kunci pencarian TOLERAN huruf mirip. Hanya untuk mencari kandidat,
    jangan dipakai untuk memutuskan benar/salah."""
    k = konsonan(kata)
    return ''.join(_PETA_KELAS.get(ch, ch) for ch in k)


class KamusRijal:
    """Indeks kamus: frekuensi kata (seluruh teks) + kepala entri (nama resmi).

    `sumber` opsional: daftar berkas kamus. Default = semua yang ada di
    KAMUS_DAFTAR (Tahdzib al-Kamal + Mizan al-I'tidal). Makin banyak kamus
    sepakat, makin kuat buktinya.
    """

    def __init__(self, sumber=None):
        self.frekuensi = Counter()      # kata -> berapa kali di seluruh kitab
        self.kepala = Counter()         # kata -> berapa kali di KEPALA ENTRI
        self.entri = []                 # [(nomor, frasa_nama)]
        self.konsonan_freq = Counter()  # konsonan -> frekuensi seluruh teks
        self.konsonan_kepala = Counter()  # konsonan -> frekuensi di kepala entri
        self.kitab = []                 # nama kitab yang berhasil dimuat
        if sumber is None:
            sumber = [d for d in KAMUS_DAFTAR
                      if os.path.exists(os.path.join(KAMUS_DIR, d['berkas']))]
        for d in sumber:
            self._muat_satu(d)

    def _muat_satu(self, deskriptor):
        jalur = os.path.join(KAMUS_DIR, deskriptor['berkas'])
        if not os.path.exists(jalur):
            return
        mentah = open(jalur, encoding='utf-8').read()
        self.kitab.append(deskriptor['kitab'])

        # ---- kepala entri (dari teks MENTAH, sebelum '#' dibuang) ----
        pola = None
        if deskriptor.get('pola_kepala'):
            pola = re.compile(deskriptor['pola_kepala'], re.M)
        elif 'Mizan' in deskriptor['kitab']:
            pola = POLA_KEPALA_MIZAN
        kepala_kitab = []
        if pola:
            for nomor, frasa in pola.findall(mentah):
                f = norm(frasa)
                if f:
                    kepala_kitab.append((int(nomor), f))
                    self.entri.append((int(nomor), f))

        # ---- frekuensi kata dari teks BERSIH ----
        t = re.sub(r'#META#.*', '', mentah)
        t = re.sub(r'PageV\d+P\d+', ' ', t)
        t = re.sub(r'ms\d+', ' ', t)
        t = t.replace('~~', ' ').replace('#', ' ')
        for w in norm(t).split():
            if len(w) >= 3:
                self.frekuensi[w] += 1
                k = konsonan(w)
                if len(k) >= 3:
                    self.konsonan_freq[k] += 1

        # ---- dari kepala entri: kata & konsonan yang menandakan NAMA ----
        for _, frasa in kepala_kitab:
            for w in frasa.split():
                if len(w) >= 3:
                    self.kepala[w] += 1
                    k = konsonan(w)
                    if len(k) >= 3:
                        self.konsonan_kepala[k] += 1

    # ---- pencarian ----
    def skor_bentuk(self, kata):
        """Skor sebuah bentuk ejaan. Makin tinggi, makin 'resmi' di kamus."""
        w = norm(kata)
        if not w:
            return 0
        return self.kepala.get(w, 0) * 1000 + self.frekuensi.get(w, 0)

    def ada_di_kamus(self, kata):
        w = norm(kata)
        return self.frekuensi.get(w, 0) > 0

    def kandidat_bentuk(self, kata, min_len=3, luas=True):
        """Bentuk di kamus yang konsonannya sama dengan `kata`.

        `luas=True` (default): kalau pencarian konsonan tepat tidak menemukan
        apa pun, coba lagi dengan `konsonan_luas` (toleran huruf mirip ه/ح dll).
        Toleransi ini HANYA memperluas hasil pencarian; penilaian tetap memakai
        skor kamus biasa, jadi bentuk lemah tetap tidak lolos.
        """
        k = konsonan(norm(kata))
        if len(k) < min_len:
            return []
        hasil = {w for w in self.frekuensi if konsonan(w) == k}
        # SELALU tambahkan hasil pencarian luas (toleran huruf mirip), bukan
        # hanya sebagai cadangan: kadang pencarian tepat menemukan bentuk lemah
        # ('همزه'), padahal bentuk kuatnya beda satu huruf ('حمزة' dgn ح).
        # Digabung supaya keduanya ikut dinilai; skor kamus yang memutuskan.
        if luas:
            kl = konsonan_luas(norm(kata))
            if kl:
                hasil |= {w for w in self.frekuensi if konsonan_luas(w) == kl}
        return sorted(hasil, key=lambda w: -self.skor_bentuk(w))

    def ringkas(self):
        return {
            'kitab': self.kitab,
            'kepala_entri': len(self.entri),
            'kata_unik': len(self.frekuensi),
            'kepala_unik': len(self.kepala),
            'konsonan_unik': len(self.konsonan_freq),
            'nomor_entri_min': min((n for n, _ in self.entri), default=0),
            'nomor_entri_max': max((n for n, _ in self.entri), default=0),
        }


if __name__ == '__main__':
    k = KamusRijal()
    print(json.dumps(k.ringkas(), ensure_ascii=False, indent=1))
