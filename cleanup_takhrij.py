import json
import re

db_path = r"D:\saung-hadis\hadis_db.json"
db_js_path = r"D:\saung-hadis\hadis_db.js"

# Load database
print("Loading database...")
with open(db_path, 'r', encoding='utf-8') as f:
    database = json.load(f)

# Book metadata for normalization
book_meta = {
    "bukhari": {
        "n_ar": "صحيح البخاري",
        "n_translit": "Ṣaḥīḥ al-Bukhārī",
        "keywords": ["bukhari", "bukhārī"]
    },
    "muslim": {
        "n_ar": "صحيح مسلم",
        "n_translit": "Ṣaḥīḥ Muslim",
        "keywords": ["muslim"]
    },
    "tirmidhi": {
        "n_ar": "سنن الترمذي",
        "n_translit": "Sunan at-Tirmidhī",
        "keywords": ["tirmidhi", "tirmidhī", "tirmidzi"]
    },
    "abi_dawud": {
        "n_ar": "سنن أبي داود",
        "n_translit": "Sunan Abī Dāwud",
        "keywords": ["dawud", "dāwud", "daud", "abw dawd"]
    },
    "an_nasai": {
        "n_ar": "سنن النسائي",
        "n_translit": "Sunan an-Nasā’ī",
        "keywords": ["nasai", "nasā’ī", "nasa'i", "نسائي", "النسائي"]
    },
    "ibn_majah": {
        "n_ar": "سنن ابن ماجه",
        "n_translit": "Sunan Ibn Mājah",
        "keywords": ["majah", "mājah", "majih", "majah"]
    }
}

def classify_book(n_translit, n_ar):
    n_translit_lower = (n_translit or "").lower()
    n_ar_val = n_ar or ""
    
    for key, meta in book_meta.items():
        # Check keywords in translit
        for kw in meta["keywords"]:
            if kw in n_translit_lower:
                return key
        # Check keywords in arabic
        if key == "an_nasai" and ("نسائي" in n_ar_val or "النسائي" in n_ar_val):
            return key
        elif key == "bukhari" and "بخاري" in n_ar_val:
            return key
        elif key == "muslim" and "مسلم" in n_ar_val:
            return key
        elif key == "tirmidhi" and "ترمذي" in n_ar_val:
            return key
        elif key == "abi_dawud" and "داود" in n_ar_val:
            return key
        elif key == "ibn_majah" and "ماجه" in n_ar_val:
            return key
            
    return None

print("Normalizing and de-duplicating takhrij entries...")
modified_count = 0

for h in database:
    original_mukhrij = h.get("mukhrij", [])
    if not original_mukhrij:
        continue
        
    seen_books = {}  # book_key -> best_entry
    other_entries = []
    
    for m in original_mukhrij:
        b_key = classify_book(m.get("n_translit"), m.get("n_ar"))
        
        if not b_key:
            # Not one of the 6 books, keep it as is
            other_entries.append(m)
            continue
            
        # Normalize fields
        m["n_ar"] = book_meta[b_key]["n_ar"]
        m["n_translit"] = book_meta[b_key]["n_translit"]
        
        # Calculate score for this entry
        # A higher score is given to entries with a URL and detailed chapters
        has_url = 1 if m.get("url") else 0
        has_chapter = 1 if (m.get("b_ar") and m.get("b_ar") != "كتاب عام" and m.get("b_ar") != "كتاب") else 0
        score = has_url + has_chapter
        
        if b_key not in seen_books:
            seen_books[b_key] = (m, score)
        else:
            prev_m, prev_score = seen_books[b_key]
            if score > prev_score:
                seen_books[b_key] = (m, score)
                
    # Rebuild mukhrij list
    new_mukhrij = []
    # Keep the order: first add the books we classified (sorted by their key or order)
    # We can follow the order of books in Kutubus Sittah
    order = ["bukhari", "muslim", "tirmidhi", "abi_dawud", "an_nasai", "ibn_majah"]
    for k in order:
        if k in seen_books:
            new_mukhrij.append(seen_books[k][0])
            
    # Add other entries
    new_mukhrij.extend(other_entries)
    
    if len(new_mukhrij) != len(original_mukhrij):
        modified_count += 1
        
    h["mukhrij"] = new_mukhrij

print(f"De-duplication complete. Modified {modified_count}/{len(database)} hadiths.")

# Save updated database
print("Saving cleaned hadis_db.json...")
with open(db_path, 'w', encoding='utf-8') as f:
    json.dump(database, f, ensure_ascii=False, indent=2)

print("Saving cleaned hadis_db.js...")
js_content = f"const DYNAMIC_HADIS_DB = {json.dumps(database, ensure_ascii=False, indent=2)};"
with open(db_js_path, 'w', encoding='utf-8') as f:
    f.write(js_content)

print("Cleanup script successfully finished.")
