#!/usr/bin/env python3
# =============================================================================
# verify_dorar.py — Verifikasi takhrij via Dorar.net (sumber eksternal gratis).
#
# Cara kerja: ambil potongan khas matan hadis -> cari di dorar_api.json ->
# jika teks cocok, simpan hasil takhrij resmi Dorar (kitab, nomor, muhaddith
# penilai, grade) KESENDAKAN dengan atribusi sumber dorar.net.
# Resumable: hadis yang sudah terverifikasi dilewati. Pemakaian:
#   python pipeline/verify_dorar.py [jumlah_batch]   (default 10)
# =============================================================================
import sqlite3, json, re, sys, time, urllib.request, urllib.parse, difflib, unicodedata, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, 'data', 'saung_master.db')
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36',
    'Accept': 'application/json, text/plain, */*',
    'Referer': 'https://dorar.net/',
}

def norm_ar(s):
    if not s: return ''
    out = []
    for ch in str(s).strip():
        o = ord(ch)
        if 0x64B <= o <= 0x652: continue
        if ch in 'أإآٱ': ch = 'ا'
        elif ch == 'ى': ch = 'ي'
        elif ch == 'ة': ch = 'ه'
        if ch in '،؛؟!.,:"()[]«»': continue
        out.append(ch.lower())
    return ''.join(out)

def decode_html(s):
    for a, b in [('&quot;','"'),('&amp;','&'),('&lt;','<'),('&gt;','>'),('&#39;',"'"),('&nbsp;',' ')]:
        s = s.replace(a, b)
    return s

def parse_dorar(html):
    hadiths = re.findall(r'<div class="hadith"[^>]*>([\s\S]*?)</div>', html, re.I)
    infos = re.findall(r'<div class="hadith-info">([\s\S]*?)</div>', html, re.I)
    out = []
    for h, info in zip(hadiths, infos):
        def field(label):
            m = re.search(r'<span class="info-subtitle">' + label + r':</span>([\s\S]*?)(?=<span class="info-subtitle"|$)', info)
            return re.sub(r'\s+', ' ', re.sub(r'<[^>]*>', '', decode_html(m.group(1)))).strip() if m else ''
        sharh = re.search(r'/hadith/sharh/(\d+)', info) or re.search(r'/hadith/sharh/(\d+)', h)
        out.append({
            'teks': re.sub(r'<[^>]*>', '', decode_html(h)).strip(),
            'rawi': field('الراوي'), 'muhaddith': field('المحدث'),
            'kitab': field('المصدر'), 'nomor': field('الصفحة أو الرقم'),
            'grade': field('خلاصة حكم المحدث'),
            'url': ('https://dorar.net/hadith/sharh/' + sharh.group(1)) if sharh else 'https://dorar.net',
        })
    return out

def kanonik_grade(raw):
    t = str(raw or '').lower()
    if ('hasan' in t or 'حسن' in t) and ('sahih' in t or 'صحيح' in t): return 'hasan_sahih'
    if 'sahih' in t or 'صحيح' in t: return 'sahih'
    if 'hasan' in t or 'حسن' in t: return 'hasan'
    if 'daif' in t or 'dhaif' in t or 'ضعيف' in t: return 'dhaif'
    if 'maudu' in t or 'موضوع' in t: return 'maudhu'
    return 'lainnya'

def main(limit):
    con = sqlite3.connect(DB)
    rows = con.execute('''
        SELECT h.id, h.matan_ar FROM hadis h
        LEFT JOIN takhrij_eksternal t ON t.hadis_id = h.id AND t.sumber LIKE 'dorar.net%'
        WHERE t.id IS NULL ORDER BY h.id LIMIT ?''', (limit,)).fetchall()
    print(f'batch: {len(rows)} hadis diproses', flush=True)
    ok = gagal = cocok = 0
    for hid, matan in rows:
        kata = norm_ar(matan).split()
        if len(kata) < 8: continue
        # potongan khas diambil dari bagian MATAN (belakang teks), bukan rangkaian
        # sanad yang kata-katanya generik (حدثنا/قال) — dulu menyebabkan salah cocok
        pos = max(0, int(len(kata) * 0.7) - 5)
        window = ' '.join(kata[pos:pos + 10])
        skey = window
        url = 'https://dorar.net/dorar_api.json?skey=' + urllib.parse.quote(skey)
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=20) as r:
                data = json.loads(r.read().decode('utf-8'))
            hasil = parse_dorar(data.get('ahadith', {}).get('result', ''))
            best, skor = None, 0.0
            for res in hasil:
                teks_n = norm_ar(res['teks'])
                rasio = difflib.SequenceMatcher(None, window, teks_n[:len(window)+40]).ratio()
                if window in teks_n: rasio = max(rasio, 0.99)
                if rasio > skor: best, skor = res, rasio
            if best and skor >= 0.75:
                st = 'terverifikasi' if skor >= 0.85 else 'perlu_verifikasi'
                con.execute('''INSERT INTO takhrij_eksternal
                    (hadis_id,kitab,nomor,muhaddith,rawi,grade,kutipan,url,sumber,skor_cocok,data_status)
                    VALUES (?,?,?,?,?,?,?,?,?,?,?)''',
                    (hid, best['kitab'], best['nomor'], best['muhaddith'], best['rawi'], best['grade'],
                     best['teks'][:500], best['url'], 'dorar.net (takhrij resmi Dorar)', round(skor, 3), st))
                if best['muhaddith'] and best['grade'] and skor >= 0.85:
                    con.execute('''INSERT INTO grading (hadis_id,nama_penilai,grade_kanonik,grade_mentah,kutipan,kitab_rujukan,sumber,data_status)
                        VALUES (?,?,?,?,?,?,?,?)''',
                        (hid, best['muhaddith'], kanonik_grade(best['grade']), best['grade'], '',
                         f"{best['kitab']} No. {best['nomor']}",
                         f"dorar.net — {best['kitab']} No. {best['nomor']}", 'terverifikasi'))
                cocok += 1
            else:
                gagal += 1
            ok += 1
        except Exception as e:
            print(f'  hadis {hid}: ERROR {str(e)[:90]}', flush=True)
            gagal += 1
            time.sleep(4)
        con.commit()
        time.sleep(2)  # sopan pada server Dorar
    n = con.execute("SELECT COUNT(*) FROM takhrij_eksternal").fetchone()[0]
    print(f'selesai: {ok} dicari, {cocok} cocok, {gagal} gagal | total terverifikasi Dorar: {n}', flush=True)
    con.execute("INSERT INTO log (aksi, detail) VALUES ('verifikasi_dorar', ?)",
                (json.dumps({'dicari': ok, 'cocok': cocok, 'gagal': gagal}, ensure_ascii=False),))
    con.commit(); con.close()

if __name__ == '__main__':
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 10)
