# -*- coding: utf-8 -*-
"""
pipeline/sanad_matan_splitter.py
Pemisah deterministik sanad dan matan hadis nabawi berbasis regex penanda periwayatan Arab.
Menghilangkan halusinasi klasifikasi sanad/matan sebelum teks diproses oleh Al-Lughawi.
"""

import re
from typing import Dict, Any

# Frasa penanda transisi dari sanad menuju matan sabda Rasulullah ﷺ
TRANSITION_MARKERS = [
    r'قَالَ\s*:\s*قَالَ\s+رَسُولُ\s+اللَّهِ\s+صَلَّى\s+اللهُ\s+عَلَيْهِ\s+وَسَلَّمَ',
    r'قَالَ\s*:\s*سَمِعْتُ\s+رَسُولَ\s+اللَّهِ\s+صَلَّى\s+اللهُ\s+عَلَيْهِ\s+وَسَلَّمَ',
    r'أَنَّ\s+رَسُولَ\s+اللَّهِ\s+صَلَّى\s+اللهُ\s+عَلَيْهِ\s+وَسَلَّمَ\s+قَالَ',
    r'عَنْ\s+رَسُولِ\s+اللَّهِ\s+صَلَّى\s+اللهُ\s+عَلَيْهِ\s+وَسَلَّمَ\s+قَالَ',
    r'سَمِعْتُ\s+رَسُولَ\s+اللَّهِ\s+صَلَّى\s+اللهُ\s+عَلَيْهِ\s+وَسَلَّمَ\s+يَقُولُ',
    r'رَسُولَ\s+اللَّهِ\s+صَلَّى\s+اللهُ\s+عَلَيْهِ\s+وَسَلَّمَ\s+يَقُولُ',
    r'قَالَ\s+رَسُولُ\s+اللَّهِ\s+صَلَّى\s+اللهُ\s+عَلَيْهِ\s+وَسَلَّمَ',
    r'عَنِ\s+النَّبِيِّ\s+صَلَّى\s+اللهُ\s+عَلَيْهِ\s+وَسَلَّمَ\s+قَالَ',
    r'أَنَّ\s+النَّبِيَّ\s+صَلَّى\s+اللهُ\s+عَلَيْهِ\s+وَسَلَّمَ\s+قَالَ',
    r'قَالَ\s+النَّبِيُّ\s+صَلَّى\s+اللهُ\s+عَلَيْهِ\s+وَسَلَّمَ',
    r'عَنْهُ\s+قَالَ\s*:\s*قَالَ',
    r'عَنْهَا\s+قَالَتْ\s*:\s*قَالَ',
]

def remove_tashkeel(text: str) -> str:
    """Menghapus harakat / syakal Arab untuk pencocokan deterministik."""
    if not text:
        return ""
    return re.sub(r'[\u0617-\u061A\u064B-\u0652]', '', text)


def split_sanad_matan_deterministik(full_text_ar: str) -> Dict[str, str]:
    """
    Memisahkan sanad dan matan secara deterministik tanpa LLM.
    Return dict: {'sanad_part': str, 'matan_part': str, 'split_method': str}
    """
    if not full_text_ar:
        return {"sanad_part": "", "matan_part": "", "split_method": "empty"}

    text = full_text_ar.strip()

    # Cek 1: Jika matan diawali tanda petik kurung Arab « ... »
    bracket_match = re.search(r'[«"“](.*?)[»"”]', text, re.DOTALL)
    if bracket_match and bracket_match.start() > 20:
        sanad_text = text[:bracket_match.start()].strip()
        matan_text = text[bracket_match.start():].strip().strip('«»"“”')
        return {
            "sanad_part": sanad_text,
            "matan_part": matan_text,
            "split_method": "quotation_bracket"
        }

    # Cek 2: Pencocokan regex frasa penanda sabda Nabi
    for pattern in TRANSITION_MARKERS:
        m = re.search(pattern, text)
        if m:
            split_point = m.end()
            sanad_text = text[:split_point].strip()
            matan_text = text[split_point:].strip()
            if matan_text.startswith(':'):
                matan_text = matan_text[1:].strip()
            matan_text = matan_text.strip('«»"“”').strip()
            return {
                "sanad_part": sanad_text,
                "matan_part": matan_text,
                "split_method": f"marker_regex:{pattern[:25]}"
            }

    # Cek 3: Fallback versi tanpa harakat
    clean_text = remove_tashkeel(text)
    clean_markers = [
        r'قال\s*:\s*قال\s+رسول\s+الله\s+صلى\s+الله\s+عليه\s+وسلم',
        r'سمعت\s+رسول\s+الله\s+صلى\s+الله\s+عليه\s+وسلم',
        r'قال\s+رسول\s+الله\s+صلى\s+الله\s+عليه\s+وسلم',
        r'عن\s+النبي\s+صلى\s+الله\s+عليه\s+وسلم\s+قال',
        r'ان\s+رسول\s+الله\s+صلى\s+الله\s+عليه\s+وسلم\s+قال',
    ]
    for pattern in clean_markers:
        m = re.search(pattern, clean_text)
        if m:
            # Cari posisi perkiraan karakter di teks asli
            approx_end = m.end()
            # Estimasi pemotongan berbasis rasio panjang
            ratio = len(text) / max(1, len(clean_text))
            cut_idx = min(len(text), int(approx_end * ratio))
            sanad_text = text[:cut_idx].strip()
            matan_text = text[cut_idx:].strip().strip(':').strip('«»"“”').strip()
            return {
                "sanad_part": sanad_text,
                "matan_part": matan_text,
                "split_method": "clean_marker_fallback"
            }

    # Jika tidak ada penanda periwayatan yang cocok, teks dianggap seluruhnya matan
    return {
        "sanad_part": "",
        "matan_part": text,
        "split_method": "full_matan_fallback"
    }
