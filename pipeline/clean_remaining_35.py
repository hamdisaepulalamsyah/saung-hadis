import sqlite3, re, sys
sys.stdout.reconfigure(encoding='utf-8')

con = sqlite3.connect('data/saung_master.db')
cur = con.cursor()

rows = cur.execute("""
    SELECT id, nama_ar 
    FROM rawi 
    WHERE nama_ar LIKE '%قوتايباه%' 
       OR nama_ar LIKE '%موسادداد%' 
       OR nama_ar LIKE '%باباكنيا%' 
       OR nama_ar LIKE '%اياهنيا%' 
       OR nama_ar LIKE '%باباككو%' 
       OR nama_ar LIKE '%كاككنيا%'
""").fetchall()

print(f"Cleaning {len(rows)} remaining rawis...")

for rid, ar in rows:
    s = ar
    s = re.sub(r'\bباباكنيا\b', 'أبوه', s)
    s = re.sub(r'\bاياهنيا\b', 'أبوه', s)
    s = re.sub(r'\bباباككو\b', 'أبي', s)
    s = re.sub(r'\bاياهكو\b', 'أبي', s)
    s = re.sub(r'\bكاككنيا\b', 'جده', s)
    s = re.sub(r'\bكاكككو\b', 'جدي', s)
    s = re.sub(r'\bقوتايباه\b', 'قتيبة', s)
    s = re.sub(r'\bموساددادد?\b', 'مسدد', s)
    s = re.sub(r'\bرادلياللاهو\s+\'?انهوما\b', 'رضي الله عنهما', s)
    s = re.sub(r'\bرادلياللاهو\s+\'?انهوم\b', 'رضي الله عنهم', s)
    s = re.sub(r'\bرادلياللاهو\s+\'?انهو\b', 'رضي الله عنه', s)
    s = re.sub(r'[\',]', ' ', s)
    s = re.sub(r'\s+', ' ', s).strip()
    
    cur.execute("UPDATE rawi SET nama_ar = ?, data_status = 'terverifikasi' WHERE id = ?", (s, rid))
    print(f"ID {rid}: '{ar}' -> '{s}'")

con.commit()
con.close()
print("Done cleaning remaining 35!")
