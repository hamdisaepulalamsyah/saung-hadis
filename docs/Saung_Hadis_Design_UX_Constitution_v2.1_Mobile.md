# SAUNG HADIS --- DESIGN & UX CONSTITUTION v2

## Master specification for clean, scholarly, non-AI-slop vibecoding

**Product:** Saung Hadis\
**Positioning:** Ensiklopedia & Verifikasi Hadis\
**Primary character:** Modern scholarly digital library\
**Primary users:** Mahasiswa Ilmu Hadis, peneliti, pengajar, pembaca
hadis, dan pengguna umum yang ingin menelusuri sumber hadis.

------------------------------------------------------------------------

# 0. PURPOSE

This document is the visual, UX, information-architecture, and
implementation constitution for Saung Hadis.

The goal is NOT to redesign Saung Hadis into a generic modern SaaS
dashboard.

The goal is:

> Build a modern digital environment for studying, reading, comparing,
> and tracing hadith sources while preserving a calm scholarly
> character.

The existing Design System Blueprint remains the foundation:

-   Color System
-   Typography Scale
-   Spacing & Grid
-   UI Components
-   Icons & Iconography
-   Motion & Animation
-   Do's & Don'ts
-   Design System Checklist

The original blueprint specifically establishes semantic color tokens, a
4px spacing base, a 12-column grid, component states, consistent
iconography, purposeful motion, and avoidance of arbitrary styling.
These principles remain mandatory.

------------------------------------------------------------------------

# 1. PRODUCT DESIGN NORTH STAR

Saung Hadis should feel like:

> **A scholarly digital library with modern research tools.**

It should NOT feel like:

-   an AI SaaS dashboard
-   a generic Islamic landing page
-   a template marketplace website
-   a Notion clone
-   a crypto dashboard
-   an overdecorated "premium" AI website

### Core feeling

``` text
Calm
Trustworthy
Scholarly
Readable
Precise
Focused
Modern
Human
```

### Visual priority

``` text
CONTENT
  ↓
HIERARCHY
  ↓
READABILITY
  ↓
SOURCE / EVIDENCE
  ↓
INTERACTION
  ↓
DECORATION
```

Decoration is the lowest priority.

------------------------------------------------------------------------

# 2. DESIGN PRINCIPLES

## Principle 01 --- Content is the interface

The hadith, kitab, sanad, perawi, and source relationships are the
visual identity.

Do not decorate them excessively.

## Principle 02 --- Not everything is a card

Cards are a tool, not the default container.

Use:

-   whitespace
-   alignment
-   typography
-   dividers
-   indentation
-   grouping

before adding another card.

## Principle 03 --- Density follows task

Browsing can be compact.

Reading should be spacious.

Research can be information-dense.

Do not force one density onto every page.

## Principle 04 --- Source before spectacle

For scholarly information, show where information comes from.

A source link is more valuable than a decorative animation.

## Principle 05 --- Modern behavior, scholarly presentation

Use modern interaction:

-   instant search
-   keyboard shortcuts
-   filtering
-   responsive layouts
-   comparison
-   graph exploration

without turning the UI into a generic SaaS dashboard.

## Principle 06 --- Restraint creates identity

The interface should become recognizable through:

-   typography
-   Arabic presentation
-   spacing
-   source hierarchy
-   restrained orange accent
-   consistent navigation

rather than visual effects.

------------------------------------------------------------------------

# 3. ANTI-AI-SLOP CONSTITUTION

This section has higher priority than aesthetic improvisation.

## NEVER generate by default

-   Gradient backgrounds
-   Purple/blue AI gradients
-   Glassmorphism
-   Neon glows
-   Floating blobs
-   Decorative 3D objects
-   Excessive blur
-   Excessive drop shadows
-   Every section inside a card
-   Excessive pills
-   Excessive badges
-   Emoji as UI icons
-   Random icon combinations
-   Decorative charts
-   Fake statistics
-   Huge centered hero sections without functional purpose
-   Excessive symmetrical 3-column card grids
-   Arbitrary 12px/16px/24px styling everywhere without hierarchy
-   Random rounded corners
-   Random border colors
-   Excessive orange
-   Animation on every component
-   "Premium" effects that do not improve comprehension

## DO

-   Use typography to create hierarchy.
-   Use whitespace intentionally.
-   Use dividers where appropriate.
-   Use flat content sections.
-   Use cards only when grouping or interaction benefits from them.
-   Use one strong accent.
-   Use subtle elevation.
-   Use consistent iconography.
-   Let Arabic content breathe.
-   Make source relationships visible.
-   Make information architecture obvious.
-   Design for actual tasks.

------------------------------------------------------------------------

# 4. VISUAL LANGUAGE

## Base palette

Preserve the original Design System Blueprint semantic-token philosophy.

Do not hardcode raw colors throughout components.

Suggested Saung Hadis semantic language:

``` text
--background
--surface
--surface-subtle
--surface-elevated

--text-primary
--text-secondary
--text-muted
--text-disabled

--border
--border-subtle
--border-strong

--brand
--brand-hover
--brand-active

--success
--warning
--error
--info

--focus-ring
```

## Saung Hadis accent

Warm orange is the identity accent.

Use it selectively for:

-   primary actions
-   active navigation
-   important scholarly labels
-   selected states
-   source emphasis
-   small visual anchors

Do NOT use orange on every heading, badge, border, and icon.

The accent should become more meaningful by appearing less frequently.

------------------------------------------------------------------------

# 5. SURFACE HIERARCHY

Use three primary levels:

``` text
Level 0 — Page
Level 1 — Section / reading surface
Level 2 — Interactive object / elevated content
```

Avoid:

``` text
Page
 → Card
   → Card
     → Card
       → Card
```

Nested cards should be rare.

### Prefer

``` text
Page
────────────────────
Section title

Content

────────────────────
Next section
```

over:

``` text
┌────────────────────┐
│ ┌────────────────┐ │
│ │ ┌────────────┐ │ │
│ │ │ Content    │ │ │
│ │ └────────────┘ │ │
│ └────────────────┘ │
└────────────────────┘
```

------------------------------------------------------------------------

# 6. TYPOGRAPHY CONSTITUTION

Preserve the original blueprint's type scale and weight hierarchy.

## UI type

``` text
48px / 800
36px / 700
28px / 700
22px / 600
18px / 400
15px / 400
13px / 400
11px / 500
```

## Arabic reading type

Arabic text is NOT merely another UI label.

Create a dedicated Arabic reading system:

``` text
Arabic Display
Arabic Hadith
Arabic Commentary
Arabic Metadata
Arabic UI
```

### Rules

-   Use a highly readable Arabic typeface.
-   Provide comfortable line height.
-   Preserve RTL direction.
-   Keep diacritics legible.
-   Do not force Arabic into tiny cards.
-   Avoid excessive bolding of Arabic text.
-   Allow font-size controls.
-   Allow line-height controls where practical.

### Reading controls

``` text
A−   A+
Line spacing − / +
Reading mode
```

------------------------------------------------------------------------

# 7. SPACING CONSTITUTION

Preserve the original 4px base unit.

``` text
4
8
12
16
24
32
48
64
```

### Hierarchy

``` text
4px   micro
8px   tight
12px  compact
16px  standard
24px  grouping
32px  major grouping
48px  section
64px  major page separation
```

Do not create random values simply to make alignment look "perfect."

------------------------------------------------------------------------

# 8. RADIUS / BORDER / SHADOW

Use restrained geometry.

### Radius

Prefer a small system:

``` text
sm
md
lg
```

Do not combine:

-   sharp cards
-   pill cards
-   24px rounded cards
-   9999px pills

without semantic purpose.

### Borders

Borders are for:

-   inputs
-   selectable objects
-   data boundaries
-   important content grouping
-   state indication

### Shadows

Use subtle shadows only for:

-   floating menus
-   dialogs
-   elevated surfaces
-   important overlays

Flat surfaces should remain flat.

------------------------------------------------------------------------

# 9. NAVIGATION ARCHITECTURE

Current core navigation:

``` text
Beranda
Pencarian
Jelajah Bab
Perawi
Daftar Kajian
Tentang
```

Maintain these concepts, but prioritize user tasks.

## Recommended information architecture

``` text
Saung Hadis

Cari
├── Hadis
├── Perawi
├── Kitab
└── Bab

Jelajah
├── Kitab
├── Bab
└── Perawi

Kajian
├── Kajian Saya
├── Tersimpan
└── Riwayat Penelitian

Tentang
```

### Navigation principle

"Beranda" and "Tentang" are secondary to actual research actions.

The primary navigation should answer:

> "What can I investigate?"

------------------------------------------------------------------------

# 10. COMMAND PALETTE

If Ctrl/Cmd + K exists, make it genuinely useful.

``` text
Search Hadis
Search Perawi
Search Kitab
Search Bab

Open saved research
Continue last research

Reading Mode
Focus Mode

Increase Arabic text
Decrease Arabic text

Toggle theme
```

Keyboard navigation should work.

------------------------------------------------------------------------

# 11. HOMEPAGE --- RECOMMENDED STRUCTURE

The current homepage already contains:

-   branding
-   Bismillah
-   Arabic title
-   search
-   degree filters
-   Kutubut Tis'ah
-   Musthalah Hadis
-   sanad flow

Do not remove these concepts.

Reorder them around the user's main task.

## Recommended

``` text
Header

Bismillah
Saung Hadis
Ensiklopedia & Verifikasi Hadis

[ Cari hadis, perawi, kitab, atau potongan matan... ]

[ Semua ] [ Sahih ] [ Hasan ] [ Dha'if ] [ Maudhu' ]

Quick access:
Kitab · Perawi · Bab · Kajian

────────────────────────

Kutubut Tis'ah

────────────────────────

Musthalah Hadis
```

### Search should visually dominate.

The homepage is not merely a marketing landing page.

It is the entry point to research.

------------------------------------------------------------------------

# 12. SEARCH --- CORE PRODUCT

Search should support:

``` text
Matan
Perawi
Kitab
Bab
Nomor hadis
```

## Search modes

``` text
All
Hadis
Perawi
Kitab
Bab
```

## Advanced filters

``` text
Derajat
Kitab
Perawi
Bab
Sumber
```

## Search result hierarchy

Each result should answer quickly:

``` text
What is this?
Where is it from?
What is its status?
Why is it relevant?
```

Avoid showing too much metadata before the title/matan.

------------------------------------------------------------------------

# 13. HADITH DETAIL --- THE MOST IMPORTANT PAGE

The current hadith detail page has a strong information architecture:

-   selected hadith
-   Arabic matan
-   translation
-   source
-   controls
-   tabbed research sections
-   syarah
-   takhrij
-   nuqqad
-   sanad

Keep that architecture.

Improve its hierarchy.

## Recommended order

``` text
Breadcrumb / back

Hadith identity
Status
Book / number

Matan
Arabic text

Translation

Research tabs
├── Overview
├── Sanad
├── Status & Nuqqad
├── Fawa'id
├── Takhrij
└── Syarah

Current tab content
```

The hadith itself must remain the visual anchor.

------------------------------------------------------------------------

# 14. READING MODE

Add a distraction-free reading mode.

Hide:

-   large navigation
-   unnecessary controls
-   decorative elements
-   unrelated cards

Show:

``` text
Book
Hadith number

Arabic matan

Translation

Source

Syarah / commentary
```

Optional side navigation:

``` text
Matan
Translation
Sanad
Takhrij
Syarah
Notes
```

------------------------------------------------------------------------

# 15. FOCUS MODE

Shortcut:

``` text
Ctrl/Cmd + Shift + F
```

Behavior:

-   hide global navigation
-   expand reading column
-   increase Arabic readability
-   preserve source identity
-   keep only essential reading controls

Do not make Focus Mode visually dramatic.

It should feel like the interface simply gets out of the way.

------------------------------------------------------------------------

# 16. HADITH COMPARISON

Introduce:

## Bandingkan Riwayat

When multiple sources contain related material:

``` text
Bukhari
Muslim
Tirmidzi
Abu Dawud
...
```

Display:

``` text
Source
Hadith number
First narrator
Matan
Additional wording
Chain
```

### Highlight differences

Use subtle inline highlighting.

Never make comparison visually noisy.

------------------------------------------------------------------------

# 17. SOURCE / EVIDENCE TRAIL

For every important scholarly claim, provide:

``` text
Sumber
Rujukan
Kitab
Bab
Nomor
Ulama / penilai
```

Add a compact action:

``` text
Mengapa?
```

or:

``` text
Lihat sumber
```

The interface should help users distinguish:

``` text
Primary source
Secondary source
Scholarly commentary
Editorial explanation
AI-assisted discovery
```

Do not visually present these as if they have identical authority.

------------------------------------------------------------------------

# 18. AI ASSISTANCE RULE

AI may assist discovery, organization, comparison, and navigation.

AI must not visually masquerade as the ultimate authority on hadith
grading.

Prefer language such as:

``` text
Bantuan Penelusuran
Analisis Riwayat
Temukan Sumber Terkait
Ringkasan Syarah
Kandidat Riwayat Serupa
```

Avoid presenting AI output as:

``` text
AI memutuskan: Sahih
AI menetapkan: Dha'if
```

Where scholarly grading is shown, display the relevant attributed
source.

------------------------------------------------------------------------

# 19. SANAD EXPLORER

The existing vertical sanad visualization is useful.

Upgrade it from static cards into an interactive chain.

## Base view

``` text
Rasulullah ﷺ
      ↓
Sahabat
      ↓
Tabi'in
      ↓
Tabi'ut Tabi'in
      ↓
Mukharij
```

## Detailed view

Each node:

``` text
Name
Generation
Status / descriptor
Arabic name
Detail →
```

Clicking a narrator opens a contextual detail panel.

### Interaction

When a narrator is selected:

-   highlight the narrator
-   highlight connected edges
-   show relevant teacher/student relationships
-   preserve the current reading context

------------------------------------------------------------------------

# 20. SANAD GRAPH --- ADVANCED FEATURE

Represent relationships as a graph.

``` text
Narrator
  ↓
Teacher
  ↓
Student
  ↓
Compiler
```

Potential actions:

``` text
Focus narrator
Show teachers
Show students
Show related chains
Compare chains
```

Do not show the graph by default if it makes the basic reading task
harder.

Progressive disclosure is mandatory.

------------------------------------------------------------------------

# 21. PERAWI PAGE

The current three-column card grid works for browsing a moderate number
of people, but it becomes inefficient for very large datasets.

Use two views:

``` text
Grid
List
```

Default can depend on task.

## List view

``` text
Name
Generation
Narrations
Known books
Status
```

## Narrator detail

``` text
Name

Generation
Known kunyah / nisbah where applicable

Narration count

Teachers
Students

Books

Related hadith

Sanad appearances
```

------------------------------------------------------------------------

# 22. NARRATOR TIMELINE

Advanced feature:

``` text
Timeline

Teacher
   ↓
Narrator
   ↓
Student
```

When reliable dates exist, provide chronological context.

Do not invent dates.

If dates are uncertain:

``` text
Data tanggal tidak tersedia / diperselisihkan
```

------------------------------------------------------------------------

# 23. JELAJAH KITAB

The current 9-book grid should remain available.

Add stronger hierarchy.

Each book should show:

``` text
Name
Author
Death year where sourced
Hadith count
Book count
Degree distribution
Short description
Open collection
```

Use compact cards rather than oversized promotional cards.

------------------------------------------------------------------------

# 24. JELAJAH BAB

Structure:

``` text
Kitab
  ↓
Bab
  ↓
Hadis
```

Example:

``` text
Sahih al-Bukhari

Kitab al-'Ilm

01 — Keutamaan ilmu
02 — Menuntut ilmu
03 — Menyampaikan ilmu
...
```

A chapter page:

``` text
Chapter title
Description / metadata

Hadith count

Hadith list
```

------------------------------------------------------------------------

# 25. TAKHRIJ

The takhrij view should prioritize comparison rather than decoration.

Recommended:

``` text
Hadis utama

────────────────────────

Sumber ditemukan

Bukhari       No. 1
Muslim        No. 1907
...

────────────────────────

Kesamaan / perbedaan
```

Use tables where comparison is easier than cards.

### Important

Do not visually imply that "more sources" automatically means "more
authentic."

Display evidence, not a simplistic score.

------------------------------------------------------------------------

# 26. NUQQAD / STATUS

Current page contains a long list of scholars and their assessments.

Improve scanning:

``` text
Scholar
Assessment
Source
Reference
```

Allow filters:

``` text
Semua
Sahih
Hasan
Dha'if
Tidak ditemukan
```

Potential summary:

``` text
Penilaian yang ditemukan

Sahih      8
Hasan      2
Dha'if     0
```

This is a count of displayed/source-backed assessments, not an
independent AI verdict.

------------------------------------------------------------------------

# 27. SYARAH

Syarah should feel like reading a digital library.

Recommended structure:

``` text
Nama kitab syarah
Penulis
Jilid / halaman

Bab

Arabic commentary

Urain makna

Source
```

Avoid putting every paragraph in an isolated card.

Use editorial reading blocks.

------------------------------------------------------------------------

# 28. FAWA'ID

The current "Fawa'id Hadis" concept is useful.

Improve it as a structured note:

``` text
Fawa'id & Pelajaran

1. ...
2. ...
3. ...
```

Where possible distinguish:

``` text
Faedah
Hukum
Adab
Akidah
Fiqh
Bahasa
Manhaj
```

Do not assign classifications unless the underlying content supports
them.

------------------------------------------------------------------------

# 29. KAJIAN SAYA --- RETENTION WITHOUT GAMIFICATION

Do not use:

-   streaks
-   XP
-   badges for reading
-   artificial progress rewards

Instead use research continuity.

## Research workspace

``` text
Kajian Saya

Hadis
Perawi
Sanad
Takhrij
Syarah
Catatan
Sumber
```

A study can contain:

``` text
Title
Description
Saved hadith
Saved narrators
References
Personal notes
```

------------------------------------------------------------------------

# 30. CONTINUE RESEARCH

Homepage can show:

``` text
Lanjutkan kajian

Hadis tentang Niat
12 hadis · 7 perawi · 4 sumber

[ Lanjutkan ]
```

Also:

``` text
Terakhir dibuka
```

This creates return value without gamification.

------------------------------------------------------------------------

# 31. RESEARCH HISTORY

Track useful navigation locally/account-wise where appropriate:

``` text
Recently viewed
Recently searched
Recently compared
Recently saved
```

Keep it unobtrusive.

------------------------------------------------------------------------

# 32. CITATION GENERATOR

For students, provide:

``` text
Salin kutipan

Arabic
Translation
Source
Footnote
Bibliography
```

Possible formats:

``` text
Footnote
Bibliography
Custom
```

Do not invent bibliographic fields that are unavailable.

------------------------------------------------------------------------

# 33. QUICK COPY

Hadith page actions:

``` text
Salin Arab
Salin Terjemahan
Salin Lengkap
Salin Sumber
Bagikan
```

"Salin Lengkap" should produce:

``` text
Arabic
Translation
Book
Hadith number
URL / source identifier if available
```

------------------------------------------------------------------------

# 34. SHARE

A shared hadith should open directly to the relevant content.

Avoid generic homepage links.

Use clean share URLs where possible:

``` text
/hadits/bukhari/1
/perawi/abu-hurairah
/kitab/bukhari
```

------------------------------------------------------------------------

# 35. MOBILE CONSTITUTION

Mobile is not "desktop made smaller."

### Mobile priorities

``` text
Search
Hadith reading
Source
Navigation
Essential actions
```

Move secondary actions into:

``` text
bottom sheet
overflow menu
contextual toolbar
```

Avoid tiny controls.

The original blueprint's touch-target principle remains important:
interactive areas should have adequate touch size.

------------------------------------------------------------------------

# 36. RESPONSIVE DENSITY

Desktop:

``` text
More metadata
Side-by-side comparison
Graph + detail panel
```

Tablet:

``` text
Reduced metadata
Two-column where useful
```

Mobile:

``` text
One primary column
Progressive disclosure
Collapsible metadata
Bottom sheets
```

------------------------------------------------------------------------

# 37. ACCESSIBILITY

Mandatory:

``` text
Semantic HTML
Keyboard navigation
Visible focus
Accessible labels
Contrast
Reduced motion
RTL correctness
Screen-reader meaningful structure
```

Arabic text must remain readable at larger sizes.

Do not use color as the only indication of hadith status.

------------------------------------------------------------------------

# 38. MOTION

Preserve the original motion system:

``` text
100ms micro
200ms small
300ms medium
400ms large
500ms complex
```

And:

``` text
ease-out → enter
ease-in-out → move / resize
ease-in → exit
```

Use motion for:

-   opening panels
-   expanding sections
-   switching tabs
-   revealing details
-   graph transitions

Do not animate:

-   every card
-   every heading
-   every scroll
-   every hover with exaggerated effects

Respect reduced motion.

------------------------------------------------------------------------

# 39. COMPONENT TAXONOMY

## Primitive

``` text
Button
Input
Badge
IconButton
Divider
Tooltip
```

## Content

``` text
HadithBlock
ArabicText
TranslationBlock
SourceReference
NarratorSummary
ScholarAssessment
```

## Research

``` text
SanadNode
SanadGraph
TakhrijTable
RiwayatComparison
EvidenceTrail
CitationBlock
```

## Navigation

``` text
Navbar
Sidebar
Tabs
Breadcrumb
CommandPalette
```

## States

``` text
Skeleton
EmptyState
ErrorState
LoadingState
```

------------------------------------------------------------------------

# 40. WHEN TO USE A CARD

Use a card when:

-   an object is selectable
-   content forms a meaningful group
-   an item has independent actions
-   elevation is meaningful
-   scanning benefits from boundaries

Do NOT use a card merely because there is a heading.

------------------------------------------------------------------------

# 41. WHEN TO USE A TABLE

Use a table when the user needs to compare attributes.

Examples:

``` text
Perawi
Takhrij
Scholar assessments
Book metadata
Narration statistics
```

Tables should not become unreadable on mobile; transform them into
stacked records or horizontal scrolling where appropriate.

------------------------------------------------------------------------

# 42. WHEN TO USE A LIST

Use lists for:

-   many narrators
-   many hadith
-   chapter navigation
-   search results
-   source results
-   references

Lists are often better than card grids for research-heavy content.

------------------------------------------------------------------------

# 43. WHEN TO USE A GRAPH

Use graph visualization when relationships are the actual task.

Good:

``` text
Sanad
Teacher / student network
Related narrations
Book relationships
```

Bad:

``` text
Decorative network just to look futuristic
```

------------------------------------------------------------------------

# 44. COLOR SEMANTICS

Suggested meaning:

``` text
Orange  → Saung Hadis accent / action / selected
Green   → positive / sourced status where appropriate
Red     → error / warning / negative assessment
Blue    → neutral informational relation
Gray    → metadata / secondary
```

Do not encode complex scholarly judgments solely through colors.

Always show text labels.

------------------------------------------------------------------------

# 45. BADGE POLICY

Badges are limited.

Use badges for:

-   status
-   category
-   compact filter
-   generation
-   meaningful metadata

Do not use badges to decorate every title.

Rule:

> If removing the badge does not reduce comprehension, consider removing
> it.

------------------------------------------------------------------------

# 46. ICON POLICY

Icons should communicate actions.

Use one icon family.

Do not use icons simply to fill visual gaps.

Avoid emoji in professional UI.

------------------------------------------------------------------------

# 47. MICROCOPY

Use concise, human Indonesian.

Prefer:

``` text
Lihat sumber
Buka hadis
Bandingkan riwayat
Lihat sanad
Salin lengkap
Lanjutkan kajian
```

Avoid:

``` text
Explore Your Knowledge Journey
Unlock Your Hadith Intelligence
AI-Powered Scholarly Experience
```

The product should sound scholarly, not like marketing AI.

------------------------------------------------------------------------

# 48. TRUST DESIGN

Trust comes from:

``` text
Clear source
Clear attribution
Clear reference
Clear status
Clear uncertainty
Clear distinction between data and interpretation
```

Avoid:

``` text
"100% Verified"
"AI Certified"
"Guaranteed Authentic"
```

unless such a claim can actually be supported.

------------------------------------------------------------------------

# 49. INFORMATION HIERARCHY TEMPLATE

For scholarly pages:

``` text
1. What am I looking at?
2. Where does it come from?
3. What is the primary text?
4. What is the translation?
5. What do the sources say?
6. What relationships exist?
7. What additional interpretation exists?
8. What can I investigate next?
```

The UI should follow this order where appropriate.

------------------------------------------------------------------------

# 50. DISCOVERY LOOP

A good Saung Hadis session should naturally allow:

``` text
Search hadis
   ↓
Open hadis
   ↓
Inspect source
   ↓
Inspect sanad
   ↓
Open perawi
   ↓
See related riwayat
   ↓
Open syarah
   ↓
Save to kajian
```

Every major entity should link naturally to related entities.

This is the core of the knowledge graph.

------------------------------------------------------------------------

# 51. KNOWLEDGE GRAPH VISION

Long-term architecture:

``` text
KITAB
  │
  ├── BAB
  │     │
  │     └── HADIS
  │           │
  │           ├── SANAD
  │           │     └── PERAWI
  │           │
  │           ├── TAKHRIJ
  │           │
  │           ├── SYARAH
  │           │     └── ULAMA
  │           │
  │           └── RELATED RIWAYAT
  │
  └── AUTHOR
```

This should inform the data architecture and navigation architecture.

------------------------------------------------------------------------

# 52. PROGRESSIVE DISCLOSURE

Do not show everything at once.

Default:

``` text
Core information
```

Then:

``` text
Details
```

Then:

``` text
Advanced research
```

Example:

``` text
Hadith
 ↓
Basic information
 ↓
[Sanad]
 ↓
[Advanced sanad analysis]
```

This is especially important for beginners.

------------------------------------------------------------------------

# 53. BEGINNER VS RESEARCHER

Consider a simple toggle:

``` text
Mode:
○ Ringkas
○ Penelitian
```

### Ringkas

Shows:

-   matan
-   translation
-   source
-   basic status

### Penelitian

Shows:

-   sanad
-   takhrij
-   nuqqad
-   syarah
-   parallel narrations
-   evidence

Do not hide data permanently; just control initial complexity.

------------------------------------------------------------------------

# 54. EMPTY STATES

Never show a blank page.

Example:

``` text
Belum ada kajian

Simpan hadis atau sumber untuk mulai membangun kajian Anda.

[ Jelajah Hadis ]
```

No giant decorative illustration necessary.

------------------------------------------------------------------------

# 55. LOADING STATES

Prefer skeletons that resemble the final layout.

Avoid:

``` text
Loading...
```

for large content areas when the structure can be preserved.

------------------------------------------------------------------------

# 56. ERROR STATES

Every error should tell:

``` text
What happened
What can be done
Retry
```

Example:

``` text
Sumber belum dapat dimuat.

Coba lagi atau buka halaman sumber lainnya.

[ Coba Lagi ]
```

------------------------------------------------------------------------

# 57. DATA INTEGRITY UX

Never make the UI look more certain than the data.

When information is uncertain or unavailable:

``` text
Tidak ditemukan
Data belum tersedia
Tidak diketahui
Diperselisihkan
```

Use the appropriate wording based on actual source data.

Do not silently fill missing scholarly information.

------------------------------------------------------------------------

# 58. SEO / SHAREABLE ENTITY PAGES

Every important entity should ideally have a stable page:

``` text
/hadits/...
/kitab/...
/bab/...
/perawi/...
/syarah/...
```

This improves:

-   sharing
-   bookmarking
-   research continuity
-   discoverability

------------------------------------------------------------------------

# 59. PERFORMANCE UX

Do not sacrifice performance for visual effects.

Prioritize:

``` text
Search response
Initial content
Arabic rendering
Navigation
Data loading
```

Avoid unnecessarily heavy animation libraries and decorative assets.

------------------------------------------------------------------------

# 60. DESKTOP LAYOUT RULE

Default content width should be comfortable for reading.

Do not stretch Arabic reading text across the entire screen.

For research dashboards, wider layouts are acceptable.

For reading:

``` text
Narrower reading column
```

For comparison:

``` text
Wider research canvas
```

------------------------------------------------------------------------

# 61. READING COLUMN

Arabic hadith should have a dedicated readable measure.

Avoid extremely long lines.

Use generous:

``` text
line-height
paragraph spacing
horizontal padding
```

The reading experience should feel closer to a digital book than a
dashboard.

------------------------------------------------------------------------

# 62. FOOTER

Keep the footer quiet.

Current footer:

``` text
© 2026 Saung Hadis. Created by ILHA24.
```

is sufficient.

Do not fill it with unnecessary columns.

------------------------------------------------------------------------

# 63. PAGE-SPECIFIC RECOMMENDATIONS

## Homepage

Keep: - branding - Bismillah - search - degree filter - Kutubut Tis'ah -
Musthalah

Change: - make search dominant - reduce card repetition - introduce
quick navigation - reduce decorative container usage

## Search

Keep: - search bar - degree filter - result navigation

Change: - add search type - advanced filters - stronger result
hierarchy - list/table options

## Hadith Detail

Keep: - Arabic matan - translation - source - controls - research tabs

Change: - stronger reading hierarchy - reading mode - evidence trail -
comparison - progressive disclosure

## Sanad

Keep: - chain visualization

Change: - interactive nodes - contextual narrator panel - graph mode

## Takhrij

Keep: - parallel sources

Change: - comparison-first table - clearer source hierarchy - less
repetitive cards

## Status & Nuqqad

Keep: - scholar assessments

Change: - compact source table/list - attributed assessments - filters -
evidence links

## Fawa'id

Keep: - educational content

Change: - editorial reading block - structured points - source
attribution

## Syarah

Keep: - classical commentary

Change: - reading-first layout - fewer nested cards - clear
volume/page/source metadata

## Perawi

Keep: - search - generation filters - narrator database

Change: - list view - narrator profile - teacher/student graph - related
hadith

## Jelajah Kitab

Keep: - 9 major collections

Change: - compact metadata - stronger book navigation - chapter
exploration

## Jelajah Bab

Keep: - chapter exploration

Change: - hierarchy: Kitab → Bab → Hadis - contextual navigation

## Daftar Kajian

Keep: - saved research concept

Change: - research workspace - notes - sources - continue research -
recently viewed

------------------------------------------------------------------------

# 64. THE "3 MODES" PRODUCT MODEL

Saung Hadis should support three experiences.

## EXPLORE

Purpose:

> Find something.

UI:

``` text
Search
Filters
Lists
Cards
Navigation
```

## READ

Purpose:

> Read deeply.

UI:

``` text
Typography
Whitespace
Arabic
Translation
Syarah
Focus mode
```

## RESEARCH

Purpose:

> Investigate relationships.

UI:

``` text
Sanad
Takhrij
Comparison
Nuqqad
Sources
Graph
Notes
```

The interface can transition between these modes without feeling like
three different products.

------------------------------------------------------------------------

# 65. DESIGN REVIEW QUESTIONS

Before shipping a page, ask:

### Content

``` text
What is the user's primary task?
What is the most important information?
```

### Hierarchy

``` text
Can I understand the page in 3 seconds?
Can I scan it in 10 seconds?
```

### Containers

``` text
Does this need a card?
Could whitespace do the job?
```

### Typography

``` text
Is the hierarchy obvious?
Is Arabic readable?
```

### Source

``` text
Can I tell where this information came from?
```

### Interaction

``` text
What happens on hover?
Focus?
Active?
Loading?
Error?
Mobile?
```

### AI-slop

``` text
Did I add a gradient for no reason?
Did I add a badge for no reason?
Did I add an icon for no reason?
Did I create another card unnecessarily?
Did I add an animation because it looks cool?
```

If yes, remove it unless it has a clear product purpose.

------------------------------------------------------------------------

# 66. MASTER ANTIGRAVITY INSTRUCTION

Use this section as the compact instruction after the full design system
is loaded.

``` text
You are building Saung Hadis, a modern scholarly digital library for
searching, reading, comparing, and researching hadith.

Do not design it as a generic SaaS dashboard or AI-generated landing page.

The existing Saung Hadis information architecture and the original
Design System Blueprint are authoritative foundations.

Preserve:
- semantic color tokens
- 4px spacing system
- typography scale
- component states
- consistent iconography
- purposeful motion
- responsive behavior
- accessibility
- design-system consistency

Visual character:
- calm
- scholarly
- clean
- restrained
- readable
- modern
- human

Use typography, whitespace, alignment, dividers, and information
hierarchy as primary visual tools.

Do NOT:
- use random gradients
- use glassmorphism
- use neon/glow effects
- put every section inside a card
- overuse rounded containers
- overuse badges
- overuse icons
- use emoji as UI icons
- add decorative charts
- add random shadows
- create generic AI SaaS aesthetics
- invent visual patterns without purpose

Cards are for meaningful grouped content or interactive objects.
Use lists and tables for dense research data.
Use graph visualization only when relationships are the actual task.

Orange is the Saung Hadis accent, not the color of everything.
Use it selectively for actions, active states, important references,
and scholarly emphasis.

Arabic is a first-class reading system, not merely text inside a UI.
Give hadith and classical commentary enough width, size, line height,
and whitespace.

Every important scholarly claim should make its source and attribution
clear.

AI may assist discovery, comparison, organization, and navigation.
Do not present AI as the ultimate authority for hadith grading.
Attribute scholarly assessments to their sources.

Design three experiences:
1. Explore — search and browse
2. Read — focused reading
3. Research — sanad, takhrij, comparison, sources, and notes

Prefer progressive disclosure over showing every piece of data at once.

Before finalizing any page:
- check hierarchy
- check spacing
- check typography
- check Arabic readability
- check responsive behavior
- check accessibility
- check component states
- check source attribution
- remove unnecessary decoration
- remove unnecessary cards
- remove unnecessary badges
- remove unnecessary animation

The final result should feel like:
"a modern scholarly digital library"

not:
"an AI-generated dashboard."
```

------------------------------------------------------------------------

# 67. FINAL PRODUCT VISION

Saung Hadis should eventually allow this flow:

``` text
                 SAUNG HADIS
                      │
        ┌─────────────┼─────────────┐
        ↓             ↓             ↓
      HADIS         KITAB         PERAWI
        │             │             │
        └─────────────┼─────────────┘
                      ↓
                    BAB
                      ↓
                    SANAD
                      ↓
                  TAKHRIJ
                      ↓
                  NUQQAD
                      ↓
                   SYARAH
                      ↓
                KAJIAN SAYA
```

The user's journey should feel continuous.

They should never think:

> "Sekarang saya harus pindah fitur."

Instead:

> "Dari hadis ini, saya bisa menelusuri sumber, sanad, perawi, syarah,
> dan riwayat terkait."

That is the core product identity.

------------------------------------------------------------------------

# 68. IMPLEMENTATION PRIORITY

## Phase 1 --- UX foundation

``` text
1. Search architecture
2. Hadith detail hierarchy
3. Arabic reading system
4. Responsive behavior
5. Source attribution
6. Loading / empty / error states
```

## Phase 2 --- Research

``` text
7. Reading Mode
8. Focus Mode
9. Takhrij comparison
10. Sanad Explorer
11. Narrator profile
12. Nuqqad evidence
13. Citation generator
```

## Phase 3 --- Retention

``` text
14. Kajian Saya
15. Continue research
16. Recently viewed
17. Saved references
18. Research notes
```

## Phase 4 --- Differentiation

``` text
19. Knowledge Graph
20. Riwayat comparison
21. Similar hadith discovery
22. Sanad route comparison
23. Teacher/student network
```

------------------------------------------------------------------------

# 69. NON-NEGOTIABLE RULE

When visual quality and information density conflict:

> **Do not automatically add more cards.**

First try:

1.  typography
2.  spacing
3.  alignment
4.  divider
5.  grouping
6.  progressive disclosure
7.  list/table
8.  card only if necessary

This one rule alone should significantly reduce the AI-generated
appearance.

------------------------------------------------------------------------

# 70. DEFINITION OF DONE

A Saung Hadis page is not finished when it "looks pretty."

It is finished when:

``` text
[ ] The primary task is obvious
[ ] Information hierarchy is clear
[ ] Arabic is comfortable to read
[ ] Sources are understandable
[ ] No unnecessary cards exist
[ ] No unnecessary badges exist
[ ] No decorative AI clichés exist
[ ] Spacing follows the system
[ ] Typography follows the system
[ ] Component states are handled
[ ] Mobile behavior is intentional
[ ] Keyboard interaction works
[ ] Empty/loading/error states exist
[ ] Motion is purposeful
[ ] The page feels like Saung Hadis
```

------------------------------------------------------------------------

## END

**Saung Hadis is not a collection of pages.**

It is a connected environment for exploring hadith.

The design should make those relationships understandable, while staying
quiet enough for the scholarship to remain the focus.

------------------------------------------------------------------------

# 71. MOBILE-FIRST CONSTITUTION

Saung Hadis must be designed for **PC and smartphone as first-class
environments**.

Mobile is not a reduced desktop layout.

The same information architecture should remain intact, but the
presentation, density, navigation, and interaction model must adapt to
the available space.

## Primary rule

> **Desktop expands the workspace. Mobile simplifies the workspace.**

Do not remove important scholarly information merely because the
viewport is small.

Instead use:

-   progressive disclosure
-   collapsible sections
-   bottom sheets
-   tabs
-   horizontal scrolling where appropriate
-   contextual menus
-   stacked layouts
-   sticky controls

------------------------------------------------------------------------

# 72. RESPONSIVE BREAKPOINT STRATEGY

Do not design only for named device models.

Design around layout behavior.

Recommended conceptual ranges:

``` text
Small mobile     < 480px
Large mobile     480–767px
Tablet           768–1023px
Desktop          1024–1279px
Large desktop    1280px+
```

These are behavioral references, not rigid device assumptions.

### AI rule

Do not create a separate "mobile website."

Create one responsive system with intentional layout transformations.

------------------------------------------------------------------------

# 73. MOBILE NAVIGATION

The current desktop navbar contains:

``` text
Beranda
Pencarian
Jelajah Bab
Perawi
Daftar Kajian
Tentang
```

On mobile, do NOT squeeze all of these into a tiny horizontal navbar.

Use:

``` text
┌──────────────────────────────┐
│ Logo        Search   Menu    │
└──────────────────────────────┘
```

Then use a navigation drawer/sheet for secondary destinations.

## Recommended mobile primary navigation

Keep the most important actions immediately reachable:

``` text
Cari
Kitab
Bab
Perawi
Kajian
```

" tentang " remains secondary.

------------------------------------------------------------------------

# 74. MOBILE BOTTOM NAVIGATION

For authenticated/research-heavy usage, a bottom navigation can be
considered:

``` text
Beranda
Cari
Kitab
Kajian
Lainnya
```

Use this only if it improves repeated navigation.

Do not duplicate five navigation systems simultaneously.

### Rule

Choose one primary mobile navigation pattern.

------------------------------------------------------------------------

# 75. MOBILE SEARCH

Search is the core function.

On mobile:

``` text
┌─────────────────────────────┐
│ 🔎 Cari hadis...             │
└─────────────────────────────┘
```

Tapping search should expand into a dedicated search interface.

Use:

``` text
Recent searches
Suggested searches
Search type
Filters
```

### Filter behavior

Do not display a huge filter panel permanently.

Use:

``` text
[Filter]
```

which opens a bottom sheet:

``` text
Filter Pencarian

Derajat
☐ Sahih
☐ Hasan
☐ Dha'if
☐ Maudhu'

Kitab
[ Pilih kitab ]

Perawi
[ Pilih perawi ]

[ Terapkan ]
```

------------------------------------------------------------------------

# 76. MOBILE HADITH READING

This is the most important mobile experience.

The Arabic matan should occupy most of the available reading width.

Avoid:

``` text
tiny Arabic
large side margins
dense metadata
multiple nested cards
```

Prefer:

``` text
Book / number
Status

────────────────

Arabic matan

────────────────

Translation

────────────────

Source
```

### Arabic rules

-   Use readable font size.
-   Use generous line-height.
-   Keep RTL direction correct.
-   Avoid overly narrow text columns.
-   Do not place action buttons inside the Arabic reading area.
-   Keep controls outside the reading flow when possible.

------------------------------------------------------------------------

# 77. MOBILE HADITH ACTIONS

Desktop may show:

``` text
A-
A+
Salin Arab
Salin Lengkap
WhatsApp
Audit / source tools
```

On mobile, do not force all buttons into one row.

Use:

``` text
[ A− ] [ A+ ] [ ⋯ ]
```

The overflow menu can contain:

``` text
Salin Arab
Salin Terjemahan
Salin Lengkap
Bagikan
Simpan
Citation
```

The primary reading flow remains uncluttered.

------------------------------------------------------------------------

# 78. MOBILE HADITH TABS

The current tabs can become difficult when there are many:

``` text
Silsilah Sanad
Status & Nuqqad
Fawa'id Hadis
Takhrij & Mukhrij
Syarah Turats
```

Do not force them into tiny unreadable buttons.

Use a horizontally scrollable tab bar:

``` text
[Sanad] [Status] [Fawa'id] [Takhrij] [Syarah] →
```

Rules:

-   tabs remain one line
-   horizontal scrolling is allowed
-   active tab remains clearly visible
-   do not shrink text below comfortable readability

------------------------------------------------------------------------

# 79. MOBILE SANAD

Desktop:

``` text
Graph / vertical chain + detail panel
```

Mobile:

``` text
Rasulullah ﷺ
      ↓
'Umar
      ↓
'Alqamah
      ↓
Muhammad
      ↓
Yahya
      ↓
Bukhari
```

Each narrator is a compact expandable row.

Tap:

``` text
'Umar ibn al-Khattab
```

opens:

``` text
Bottom sheet / inline expansion

Generation
Teachers
Students
Related narrations
```

Do not force a huge graph onto a narrow screen.

### Mobile graph principle

> Show the relationship first; show graph complexity only when
> requested.

------------------------------------------------------------------------

# 80. MOBILE TAKHRIJ

Desktop can use comparison tables.

Mobile should transform them into stacked source records.

Example:

``` text
Sahih al-Bukhari
No. 1
────────────────
Status / metadata
[ Lihat riwayat ]

Sahih Muslim
No. 1907
────────────────
Status / metadata
[ Lihat riwayat ]
```

For true side-by-side comparison, allow horizontal scrolling with a
visible indication that more columns exist.

Do not compress six columns into unreadable text.

------------------------------------------------------------------------

# 81. MOBILE NUQQAD

Long scholar lists should become:

``` text
Al-Albani
Sahih
[ Lihat sumber ]

Shu'aib Al-Arna'ut
Sahih
[ Lihat sumber ]

An-Nawawi
...
```

Tap opens details.

Use progressive disclosure.

Do not show every source note, reference, and explanation at once.

------------------------------------------------------------------------

# 82. MOBILE SYARAH

Syarah is reading content.

Do not present every commentary as a tiny card.

Use:

``` text
Author
Book
Volume / page

Arabic commentary

Translation / explanation

Source
```

Keep the reading column comfortable.

------------------------------------------------------------------------

# 83. MOBILE PERAWI

The current 3-column grid must become one column.

Recommended:

``` text
Abu Hurairah
Sahabat · 5.624 riwayat
Bukhari · Muslim · Nasai
→
```

Optional compact list mode:

``` text
Abu Hurairah          Sahabat
5.624 riwayat         →
```

The user should be able to scan dozens of narrators quickly.

------------------------------------------------------------------------

# 84. MOBILE KITAB

Desktop can show a 3-column grid.

Mobile:

``` text
Sahih al-Bukhari
6.973 hadis
Sahih 6.972
Hasan 0
Dha'if 1
→ Buka koleksi
────────────────
Sahih Muslim
...
```

Cards should become compact content rows rather than tall promotional
blocks.

------------------------------------------------------------------------

# 85. MOBILE JELAJAH BAB

Use hierarchical navigation:

``` text
Sahih al-Bukhari
↓
Kitab al-'Ilm
↓
Bab
↓
Hadis
```

Use breadcrumbs sparingly.

On mobile, a "back to parent" action is often more useful than a long
breadcrumb.

------------------------------------------------------------------------

# 86. MOBILE KAJIAN

Research workspace should become a vertical structure:

``` text
Kajian Saya

Hadis
12

Perawi
7

Sumber
4

Catatan
6

[ Lanjutkan ]
```

Inside the workspace:

``` text
Overview
Hadis
Perawi
Sanad
Takhrij
Syarah
Catatan
```

Use a horizontal tab or segmented navigation.

------------------------------------------------------------------------

# 87. MOBILE COMMAND PALETTE

Ctrl/Cmd + K is desktop behavior.

Mobile equivalent:

``` text
Tap Search
```

The search overlay can contain actions:

``` text
Cari hadis
Cari perawi
Cari kitab
Cari bab

Lanjutkan kajian
Mode baca
```

Do not expose keyboard-only concepts to mobile users.

------------------------------------------------------------------------

# 88. TOUCH TARGET CONSTITUTION

All important touch interactions should have comfortable target areas.

Avoid:

``` text
tiny icon buttons
tiny close buttons
small tab hit areas
```

A 16--20px icon may sit inside a larger interactive target.

The icon itself does not need to become huge.

------------------------------------------------------------------------

# 89. MOBILE SPACING

Do not simply copy desktop spacing.

Recommended behavior:

``` text
Desktop page padding: larger
Mobile page padding: compact but breathable
```

Keep the 4px base system.

Example:

``` text
mobile horizontal padding:
16px
20px
24px
```

Choose consistently based on the component/page system.

------------------------------------------------------------------------

# 90. MOBILE TYPOGRAPHY

Do not solve mobile by making everything tiny.

Reduce display sizes when necessary, but preserve readability.

Priority:

``` text
Readable body
Readable Arabic
Clear buttons
Clear metadata
```

Small metadata can become secondary or collapsible instead of becoming
microscopic.

------------------------------------------------------------------------

# 91. MOBILE CARD POLICY

On mobile, card stacking can create an extremely long page.

Therefore:

> **If a desktop card contains only a title, metadata, and one action,
> consider turning it into a compact list row on mobile.**

Do not preserve card height merely for visual consistency.

------------------------------------------------------------------------

# 92. MOBILE STICKY ELEMENTS

Good candidates:

``` text
Search
Current hadith navigation
Reading controls
Research tabs
```

Avoid excessive sticky elements.

Never let sticky headers consume most of the screen.

------------------------------------------------------------------------

# 93. MOBILE BOTTOM SHEETS

Use bottom sheets for:

``` text
Filters
Narrator details
Source details
Share
Copy options
Advanced actions
```

Bottom sheets are preferable to opening a completely unrelated page when
the user only needs contextual information.

------------------------------------------------------------------------

# 94. MOBILE MODALS

Use full-screen modal/sheet behavior for complex tasks.

Examples:

``` text
Advanced search
Citation generator
Compare riwayat
Research notes
```

Do not squeeze complex desktop dialogs into a 320px-wide box.

------------------------------------------------------------------------

# 95. MOBILE COMPARISON

For Compare Riwayat:

Default:

``` text
Source A
Source B
Source C
```

Allow:

``` text
[Source A] [Source B]
```

with a swipeable comparison.

Alternatively use:

``` text
Differences only
```

to show only meaningful textual differences.

------------------------------------------------------------------------

# 96. MOBILE KNOWLEDGE GRAPH

Do not render the complete knowledge graph by default.

Use:

``` text
Entity
↓
Related entities

[ Sanad ]
[ Perawi ]
[ Kitab ]
[ Riwayat ]
[ Syarah ]
```

Then open a dedicated graph screen if the user requests graph
exploration.

------------------------------------------------------------------------

# 97. MOBILE PERFORMANCE

Mobile users may have:

-   slower connections
-   smaller devices
-   less memory
-   battery constraints

Prioritize:

``` text
Text first
Critical content first
Progressive loading
Lazy loading for secondary content
```

Do not load every graph, chart, and secondary dataset immediately.

------------------------------------------------------------------------

# 98. MOBILE IMAGE / DECORATION POLICY

Decorative assets should be minimized.

For Saung Hadis, text and data are the product.

Do not consume mobile viewport space with decorative hero graphics.

------------------------------------------------------------------------

# 99. MOBILE TEST MATRIX

Before shipping, test at least conceptually:

``` text
320px
360px
390px
430px
768px
1024px
1280px
1440px+
```

Check:

``` text
[ ] Navbar
[ ] Search
[ ] Hadith
[ ] Arabic
[ ] Translation
[ ] Tabs
[ ] Sanad
[ ] Takhrij
[ ] Nuqqad
[ ] Syarah
[ ] Perawi
[ ] Kitab
[ ] Kajian
[ ] Dialog
[ ] Bottom sheet
[ ] Empty state
[ ] Error state
```

------------------------------------------------------------------------

# 100. MOBILE AI IMPLEMENTATION RULE

When generating responsive UI:

``` text
Do not simply shrink the desktop layout.

For every desktop component, explicitly decide:
1. What remains visible?
2. What becomes compact?
3. What collapses?
4. What moves into an overflow menu?
5. What becomes a bottom sheet?
6. What becomes a horizontal scroll?
7. What changes from grid to list?
8. What becomes full-screen?
9. What remains sticky?
10. What can be progressively disclosed?
```

If these questions have no answer, the responsive implementation is
incomplete.

------------------------------------------------------------------------

# 101. RESPONSIVE DEFINITION OF DONE

A page is not responsive merely because:

``` text
nothing overflows
```

It is responsive when:

``` text
[ ] Primary task remains obvious
[ ] Content remains readable
[ ] Arabic remains comfortable
[ ] Navigation remains easy
[ ] Touch targets are comfortable
[ ] Dense data becomes scannable
[ ] Cards transform appropriately
[ ] Tables adapt appropriately
[ ] Tabs remain usable
[ ] Secondary information is progressively disclosed
[ ] No critical information is accidentally hidden
[ ] No horizontal overflow exists unless intentional
[ ] Loading/error/empty states work on mobile
```

------------------------------------------------------------------------

# 102. RESPONSIVE NORTH STAR

The final behavior should feel like:

### Desktop

> "Saya punya ruang untuk meneliti."

### Tablet

> "Saya bisa meneliti dengan nyaman."

### Mobile

> "Saya bisa membaca dan menelusuri tanpa merasa UI menghalangi saya."

All three are the same Saung Hadis.

Only the presentation changes.
