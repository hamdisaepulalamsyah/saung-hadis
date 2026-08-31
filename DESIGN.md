# DESIGN.md — Saung Hadis Design System

> Ensiklopedia & Verifikasi Hadis Digital
> Domain: https://saunghadis.web.id

---

## 1. Design Philosophy

**Inspirasi**: [shadcn/ui](https://ui.shadcn.com/) — clean, minimal, professional.
**Base Color**: Neutral (zinc-inspired) untuk kesan elegan & fokus pada konten.
**Prinsip**: Konten hadis adalah bintang utama — desain harus menghormati dan menonjolkan teks Arab, sanad, dan terjemahan.

---

## 2. Typography

### Font Stack (TIDAK DIUBAH — permintaan user)

| Token | Font | Weights | Fallback |
|---|---|---|---|
| `--font-latin` | Plus Jakarta Sans | 400, 500, 600, 700, 800 | -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif |
| `--font-arabic` | Scheherazade New | 400, 500, 600 | serif |

### Type Scale

| Usage | Size | Weight | Line Height | Token |
|---|---|---|---|---|
| Page title (H1) | 2rem (32px) | 800 | 1.2 | `text-3xl` |
| Section title (H2) | 1.5rem (24px) | 700 | 1.3 | `text-2xl` |
| Card title (H3) | 1.125rem (18px) | 600 | 1.4 | `text-lg` |
| Body text | 0.9375rem (15px) | 400 | 1.6 | `text-base` |
| Small / Caption | 0.8125rem (13px) | 500 | 1.5 | `text-sm` |
| Arabic text | 1.5rem (24px) | 400 | 2.0 (RTL) | `text-arabic` |
| Arabic title | 1.75rem (28px) | 600 | 1.8 | `text-arabic-lg` |

---

## 3. Color System (shadcn/ui Semantic Tokens)

### 3.1 Light Theme

| Token | Value | Deskripsi |
|---|---|---|
| `--background` | `0 0% 100%` | Background utama halaman |
| `--foreground` | `240 10% 3.9%` | Teks utama (hampir hitam) |
| `--card` | `0 0% 100%` | Background card/kartu |
| `--card-foreground` | `240 10% 3.9%` | Teks dalam card |
| `--popover` | `0 0% 100%` | Background dropdown/modal |
| `--popover-foreground` | `240 10% 3.9%` | Teks dalam popover |
| `--primary` | `240 5.9% 10%` | Warna utama (gelap — header, tombol utama) |
| `--primary-foreground` | `0 0% 98%` | Teks di atas primary (putih) |
| `--secondary` | `240 4.8% 95.9%` | Background sekunder (abu-abu muda) |
| `--secondary-foreground` | `240 5.9% 10%` | Teks di atas secondary |
| `--muted` | `240 4.8% 95.9%` | Background subtle/lemah |
| `--muted-foreground` | `240 3.8% 46.1%` | Teks lemah (placeholder, caption) |
| `--accent` | `240 4.8% 95.9%` | Background hover/interaktif |
| `--accent-foreground` | `240 5.9% 10%` | Teks di atas accent |
| `--destructive` | `0 84.2% 60.2%` | Warna error/hapus (merah) |
| `--destructive-foreground` | `0 0% 98%` | Teks di atas destructive |
| `--border` | `240 5.9% 90%` | Warna border |
| `--input` | `240 5.9% 90%` | Border input field |
| `--ring` | `240 5.9% 10%` | Ring/focus outline |
| `--radius` | `0.5rem` | Border radius default |

### 3.2 Dark Theme

| Token | Value |
|---|---|
| `--background` | `240 10% 3.9%` |
| `--foreground` | `0 0% 98%` |
| `--card` | `240 10% 3.9%` |
| `--card-foreground` | `0 0% 98%` |
| `--primary` | `0 0% 98%` |
| `--primary-foreground` | `240 5.9% 10%` |
| `--secondary` | `240 3.7% 15.9%` |
| `--secondary-foreground` | `0 0% 98%` |
| `--muted` | `240 3.7% 15.9%` |
| `--muted-foreground` | `240 5% 64.9%` |
| `--accent` | `240 3.7% 15.9%` |
| `--accent-foreground` | `0 0% 98%` |
| `--border` | `240 3.7% 15.9%` |
| `--input` | `240 3.7% 15.9%` |
| `--ring` | `240 4.9% 83.9%` |

### 3.3 Brand Accents (Saung Hadis Custom)

| Token | Value | Penggunaan |
|---|---|---|
| `--gold` | `38 92% 50%` | Aksen emas untuk elemen hadis |
| `--gold-light` | `38 92% 95%` | Background badge gold |
| `--green` | `142 76% 36%` | Shahih / sukses |
| `--green-light` | `142 76% 95%` | Background badge shahih |
| `--blue` | `221 83% 53%` | Informatif / link |
| `--blue-light` | `221 83% 95%` | Background badge info |
| `--amber` | `38 92% 50%` | Hasan / warning |
| `--red` | `0 84% 60%` | Dha'if / error |
| `--purple` | `280 60% 60%` | Maudu' / spesial |

---

## 4. Spacing & Layout

### Spacing Scale

| Token | Value | Penggunaan |
|---|---|---|
| `--spacing-xs` | `0.25rem` (4px) | Gap kecil |
| `--spacing-sm` | `0.5rem` (8px) | Padding card internal |
| `--spacing-md` | `1rem` (16px) | Padding section |
| `--spacing-lg` | `1.5rem` (24px) | Gap antar card |
| `--spacing-xl` | `2rem` (32px) | Margin section |
| `--spacing-2xl` | `3rem` (48px) | Margin page |

### Container

| Breakpoint | Max Width | Padding |
|---|---|---|
| Mobile (< 640px) | 100% | 1rem |
| Tablet (640-1024px) | 640px | 1.5rem |
| Desktop (> 1024px) | 1024px | 2rem |

---

## 5. Components

### 5.1 Card

```
┌──────────────────────────────────────┐
│  CardHeader                          │
│  ├── CardTitle (H3, 600)            │
│  └── CardDescription (muted-fg)     │
│  CardContent (body text)             │
│  CardFooter (actions, badges)        │
└──────────────────────────────────────┘
```

- **Background**: `var(--card)`
- **Border**: `1px solid var(--border)`
- **Border Radius**: `var(--radius)`
- **Shadow**: `0 1px 3px 0 rgb(0 0 0 / 0.1), 0 1px 2px -1px rgb(0 0 0 / 0.1)` (sm)
- **Padding**: `1.5rem` (24px)
- **Hover**: Subtle shadow elevation `0 4px 6px -1px rgb(0 0 0 / 0.1)`

### 5.2 Button

| Variant | Background | Text | Border |
|---|---|---|---|
| Primary | `var(--primary)` | `var(--primary-foreground)` | none |
| Secondary | `var(--secondary)` | `var(--secondary-foreground)` | none |
| Outline | transparent | `var(--foreground)` | `1px solid var(--border)` |
| Ghost | transparent | `var(--foreground)` | none |
| Destructive | `var(--destructive)` | `var(--destructive-foreground)` | none |

- **Border Radius**: `var(--radius)` = 0.5rem
- **Padding**: `0.5rem 1rem`
- **Font**: 500 weight, 0.875rem
- **Hover**: Opacity/scale shift (transform: translateY(-1px))

### 5.3 Badge / Tag Status Hukum

| Status | Background | Text | Border |
|---|---|---|---|
| Shahih | `var(--green-light)` | `var(--green)` | 1px solid green |
| Hasan | `var(--gold-light)` | `var(--gold)` | 1px solid gold |
| Dha'if | `var(--red-light)` | `var(--red)` | 1px solid red |
| Maudu' | `var(--purple-light)` | `var(--purple)` | 1px solid purple |

- **Border Radius**: `9999px` (pill)
- **Padding**: `0.125rem 0.625rem`
- **Font**: 600 weight, 0.75rem (12px), uppercase

### 5.4 Input / Search

- **Background**: `var(--background)`
- **Border**: `1px solid var(--input)`
- **Border Radius**: `var(--radius)`
- **Focus**: `2px solid var(--ring)` + `1px solid var(--ring)`
- **Padding**: `0.5rem 1rem`
- **Placeholder**: `var(--muted-foreground)`

### 5.5 Tab Navigation

- **Active tab**: `var(--primary)` background, `var(--primary-foreground)` text
- **Inactive tab**: transparent background, `var(--muted-foreground)` text
- **Border**: Bottom border `2px solid var(--border)`
- **Active border**: `2px solid var(--primary)`
- **Gap**: 0 (connected tabs)

### 5.6 Sanad Tree (Visual)

- **Node**: Card-like box with border, radius, shadow-sm
- **Connector lines**: `var(--border)` color, 1px solid
- **Level indentation**: 1.5rem per level
- **Root node**: Gold accent border-left

### 5.7 Modal / Dialog

- **Overlay**: `rgb(0 0 0 / 0.5)` backdrop
- **Content**: `var(--card)` background, `var(--radius)` border-radius
- **Shadow**: `0 25px 50px -12px rgb(0 0 0 / 0.25)`
- **Max width**: 640px (sm), 768px (md)

---

## 6. Elevation & Shadow System

| Level | Token | CSS |
|---|---|---|
| 0 (flat) | none | none |
| 1 (subtle) | shadow-sm | `0 1px 2px 0 rgb(0 0 0 / 0.05)` |
| 2 (default) | shadow | `0 1px 3px 0 rgb(0 0 0 / 0.1), 0 1px 2px -1px rgb(0 0 0 / 0.1)` |
| 3 (raised) | shadow-md | `0 4px 6px -1px rgb(0 0 0 / 0.1), 0 2px 4px -2px rgb(0 0 0 / 0.1)` |
| 4 (elevated) | shadow-lg | `0 10px 15px -3px rgb(0 0 0 / 0.1), 0 4px 6px -4px rgb(0 0 0 / 0.1)` |
| 5 (floating) | shadow-xl | `0 20px 25px -5px rgb(0 0 0 / 0.1), 0 8px 10px -6px rgb(0 0 0 / 0.1)` |

---

## 7. Animation & Motion

| Action | Duration | Easing | Effect |
|---|---|---|---|
| Hover (button/card) | 150ms | ease-out | translateY(-1px) + shadow-md |
| Page transition | 200ms | ease-in-out | fade-in opacity |
| Tab switch | 150ms | ease-in-out | content crossfade |
| Loading spinner | 800ms | linear | rotate 360deg |
| Skeleton shimmer | 2s | ease-in-out | background-position loop |

---

## 8. Iconography

- **Library**: Lucide icons (SVG inline) — konsisten dengan shadcn/ui
- **Size**: 16px (sm), 20px (md), 24px (lg)
- **Color**: Inherits from parent (`currentColor`)
- **Stroke width**: 1.5px (default Lucide)

---

## 9. Responsive Design

### Mobile First (default)

| Element | Mobile | Tablet | Desktop |
|---|---|---|---|
| Header | Full width, hamburger menu | Full width, inline nav | Full width, inline nav |
| Search bar | Full width, stacked | Full width, inline | Max 640px, centered |
| Card grid | 1 column | 2 columns | 3 columns |
| Sidebar | Hidden (drawer) | Hidden (drawer) | Visible (280px) |
| Stat cards | 2 columns | 3 columns | 4 columns |

---

## 10. Accessibility

- **Contrast**: WCAG AA minimum (4.5:1 text, 3:1 large text)
- **Focus visible**: 2px ring on all interactive elements
- **Screen reader**: All images have alt text, all buttons have aria-label
- **Keyboard**: Full tab navigation, Enter/Space to activate
- **RTL**: Arabic text uses `dir="rtl"` and `font-family: var(--font-arabic)`

---

## 11. File Structure

```
/opt/saung-hadis-frontend/
├── index.html          ← Main HTML (SPA shell)
├── index.css           ← All CSS (design system + components)
├── app.js              ← All JavaScript (logic + rendering)
├── sw.js               ← Service Worker (cache management)
├── vercel.json         ← Deployment config (cache headers)
├── hadis_search_index_slim.js  ← 38.932 hadis (slim index)
├── parallel_index.js   ← 26.918 takhrij paralel
├── rawi_index_compact.js  ← 26.351 perawi
├── rawi_bios.js        ← 27 biografi AI
├── ai_translations_by_id.js  ← AI translations
└── chunks/
    ├── chunk_0.json    ← Data hadis lengkap (500/ chunk)
    └── chunk_77.json   ← 78 chunks total (38.932 hadis)
```

---

## 12. Deployment Rules

1. **Git push** ke GitHub → Vercel auto-deploy
2. **Git identity**: `hamdisaepulalamsyah <hamdisaepulalamsyah@users.noreply.github.com>`
3. **JANGAN push ke repo orang lain** — hanya ke project Vercel sendiri
4. **Cache busting**: Setiap deploy, bump `app.js?v=X`, `index.css?v=X`, `CACHE_NAME`
5. **Data JS**: BARE assignment (`VAR = {...}`), BUKAN `const`/`let`

---

## 13. Changelog

| Date | Version | Change |
|---|---|---|
| 2026-08-31 | 1.0 | Initial DESIGN.md — shadcn/ui neutral theme migration |

---

*Dokumen ini diikuti oleh `index.css` sebagai source of truth untuk implementasi visual.*
