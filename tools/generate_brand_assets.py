import os

# Create directories
os.makedirs('brand', exist_ok=True)
os.makedirs('public/brand', exist_ok=True)

# 1. Master Paths
ROOF_LEFT = "496,204 80,498 232,498 481,316"
ROOF_RIGHT = "504,204 519,316 768,498 920,498"

H_PATH = (
    "M 639,450 "
    "L 738,521 "
    "L 738,810 "
    "L 639,810 "
    "L 639,661 "
    "C 592,659 550,680 523,698 "
    "L 523,614 "
    "C 550,587 592,576 639,576 "
    "Z"
)

S_UPPER = (
    "M 330,450 "
    "L 251,503 "
    "L 251,554 "
    "L 485,698 "
    "L 485,599 "
    "C 485,493 411,450 330,450 "
    "Z"
)

S_LOWER = (
    "M 251,633 "
    "L 441,748 "
    "C 452,738 462,742 466,754 "
    "C 467,787 438,810 401,810 "
    "L 313,810 "
    "C 271,810 251,787 251,750 "
    "Z"
)

def create_mark_svg(c_roof_left, c_roof_right, c_body, title="Saung Hadis Mark"):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 1000" fill="none" role="img" aria-label="{title}">
  <title>{title}</title>
  <g id="saung-hadis-mark">
    <!-- Atap Saung Kiri -->
    <polygon id="roof-left" points="{ROOF_LEFT}" fill="{c_roof_left}" />
    <!-- Atap Saung Kanan -->
    <polygon id="roof-right" points="{ROOF_RIGHT}" fill="{c_roof_right}" />
    <!-- Huruf S (Saung) - Upper & Lower -->
    <path id="letter-s-upper" d="{S_UPPER}" fill="{c_body}" />
    <path id="letter-s-lower" d="{S_LOWER}" fill="{c_body}" />
    <!-- Huruf H (Hadis) -->
    <path id="letter-h" d="{H_PATH}" fill="{c_body}" />
  </g>
</svg>'''

def create_full_logo_svg(c_roof_left, c_roof_right, c_body, c_title, c_subtitle, title="Saung Hadis Logo"):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 1200" fill="none" role="img" aria-label="{title}">
  <title>{title}</title>
  <!-- Mark Symbol -->
  <g id="saung-hadis-mark" transform="translate(100, 40) scale(0.8)">
    <polygon id="roof-left" points="{ROOF_LEFT}" fill="{c_roof_left}" />
    <polygon id="roof-right" points="{ROOF_RIGHT}" fill="{c_roof_right}" />
    <path id="letter-s-upper" d="{S_UPPER}" fill="{c_body}" />
    <path id="letter-s-lower" d="{S_LOWER}" fill="{c_body}" />
    <path id="letter-h" d="{H_PATH}" fill="{c_body}" />
  </g>
  <!-- Wordmark Typography -->
  <g id="wordmark" text-anchor="middle">
    <text x="500" y="930" fill="{c_title}" font-family="'Plus Jakarta Sans', 'Inter', 'Montserrat', system-ui, -apple-system, sans-serif" font-size="74" font-weight="700" letter-spacing="4">SAUNG HADIS</text>
    <text x="500" y="1000" fill="{c_subtitle}" font-family="'Plus Jakarta Sans', 'Inter', 'Montserrat', system-ui, -apple-system, sans-serif" font-size="26" font-weight="500" letter-spacing="9">ENSIKLOPEDIA &amp; VERIFIKASI HADIS</text>
  </g>
</svg>'''

def create_favicon_svg():
    # Favicon: 1:1 square, tighter padding for crystal-clear render at 16px/32px
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 1000" fill="none" role="img" aria-label="Saung Hadis Favicon">
  <g id="favicon-mark" transform="translate(0, 10)">
    <polygon points="{ROOF_LEFT}" fill="#0F2E26" />
    <polygon points="{ROOF_RIGHT}" fill="#B66B5A" />
    <path d="{S_UPPER}" fill="#0F2E26" />
    <path d="{S_LOWER}" fill="#0F2E26" />
    <path d="{H_PATH}" fill="#0F2E26" />
  </g>
</svg>'''

# Generate all assets
assets = {
    # 1. Marks
    'saung-hadis-mark.svg': create_mark_svg('#0F2E26', '#B66B5A', '#0F2E26', "Saung Hadis Mark (Primary)"),
    'saung-hadis-mark-dark.svg': create_mark_svg('#F8FAFC', '#F59E0B', '#F8FAFC', "Saung Hadis Mark (Dark Mode)"),
    'saung-hadis-mark-light.svg': create_mark_svg('#0F2E26', '#B66B5A', '#0F2E26', "Saung Hadis Mark (Light Mode)"),
    
    # 2. Logos (Full Stacked)
    'saung-hadis-logo.svg': create_full_logo_svg('#0F2E26', '#B66B5A', '#0F2E26', '#0F2E26', '#64748B', "Saung Hadis Logo (Primary)"),
    'saung-hadis-logo-dark.svg': create_full_logo_svg('#F8FAFC', '#F59E0B', '#F8FAFC', '#F8FAFC', '#94A3B8', "Saung Hadis Logo (Dark Mode)"),
    'saung-hadis-logo-light.svg': create_full_logo_svg('#0F2E26', '#B66B5A', '#0F2E26', '#0F172A', '#64748B', "Saung Hadis Logo (Light Mode)"),
    
    # 3. Favicon
    'favicon.svg': create_favicon_svg()
}

# Write files to brand/ and public/brand/
for filename, content in assets.items():
    for folder in ['brand', 'public/brand']:
        filepath = os.path.join(folder, filename)
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"Generated {filepath} ({len(content)} bytes)")

print("\nAll brand assets successfully generated!")
