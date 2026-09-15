# VIBECODING UI DESIGN SYSTEM BLUEPRINT

## Master UI rules for AI-assisted frontend development

> **Purpose:** This document translates the original *Design System
> Blueprint* into a more complete, AI-readable specification for
> vibecoding.\
> **Source preserved:** The original blueprint's foundations remain
> intact: Colors, Typography, Spacing & Grid, UI Components, Icons &
> Iconography, Motion & Animation, Do's & Don'ts, and the Design System
> Checklist.

------------------------------------------------------------------------

# 00 --- CORE PRINCIPLE

The UI must feel **intentional, consistent, restrained, and designed**,
not randomly assembled by an AI.

Treat this document as the **single visual source of truth**.

### Priority order

1.  Product usability
2.  Visual hierarchy
3.  Design-system consistency
4.  Accessibility
5.  Responsive behavior
6.  Motion polish
7.  Decorative effects

Never sacrifice hierarchy, readability, or usability for decoration.

------------------------------------------------------------------------

# 01 --- DESIGN SYSTEM FOUNDATION

A design system is a single source of truth: a collection of reusable
components guided by clear standards that can be assembled into
applications.

### Four layers

-   **Products:** apps, websites, dashboards
-   **Components:** buttons, cards, modals, inputs
-   **Patterns:** layout, navigation, forms
-   **Foundations:** colors, typography, spacing, motion

### AI rule

Before creating a new visual pattern:

1.  Check whether an existing token, component, or pattern already
    solves the problem.
2.  Reuse it if possible.
3.  Extend an existing component before creating a new one.
4.  Create a new pattern only when the existing system genuinely cannot
    express the requirement.

------------------------------------------------------------------------

# 02 --- COLOR SYSTEM

## Original blueprint rules --- PRESERVE

Define a semantic color palette. Do not use raw hex values directly in
components. Use meaningful semantic tokens.

### Primary scale

The original blueprint demonstrates:

`900 #312E81` `800 #3730A3` `700 #4338CA` `600 #4F46E5` `500 #6366F1`
`400 #818CF8` `300 #A5B4FC` `200 #C7D2FE` `100 #E0E7FF`

### Semantic tokens

``` text
bg.primary       #09090B
bg.surface       #131316
border.default   #27272A
text.primary     #FAFAFA
text.muted       #A1A1AA
brand.primary    #6366F1
status.success   #22C55E
status.error     #EF4444
```

### Rule

Prefer:

``` css
color: var(--text-primary);
```

over:

``` css
color: #1a1a2e;
```

Semantic tokens make theme switching and system-wide changes easier.

## Expanded semantic token model

``` text
background
foreground

surface
surface-subtle
surface-elevated

text-primary
text-secondary
text-muted
text-disabled
text-inverse

border-default
border-subtle
border-strong

brand-primary
brand-primary-hover
brand-primary-active
brand-secondary

success
success-subtle
warning
warning-subtle
error
error-subtle
info
info-subtle

focus-ring
overlay
```

### AI rules

-   Never invent a new color for a one-off element.
-   Reuse semantic tokens.
-   Avoid rainbow UI.
-   Status colors communicate meaning, not decoration.
-   Brand color should be concentrated around actions, selected states,
    highlights, and identity.
-   Do not use gradients unless the product's visual language explicitly
    calls for them.
-   Dark interfaces should not use pure black everywhere; maintain
    subtle surface separation.

------------------------------------------------------------------------

# 03 --- TYPOGRAPHY

## Original blueprint rules --- PRESERVE

Use a modular scale for consistent hierarchy.

### Type scale

  Token         Size   Weight
  ----------- ------ --------
  text-5xl      48px      800
  text-4xl      36px      700
  text-3xl      28px      700
  text-2xl      22px      600
  text-lg       18px      400
  text-base     15px      400
  text-sm       13px      400
  text-xs       11px      500

### Font weights

``` text
Regular    400
Medium     500
Semibold   600
Bold       700
Extrabold  800
```

### Line heights

``` text
Headings: 1.1–1.3
Body:     1.5–1.7
UI:       1.0–1.2
```

Tighter line-height for large text; looser line-height for small
readable text.

## Expanded typography rules

Define separate roles:

``` text
display
h1
h2
h3
h4
body-lg
body
body-sm
caption
label
overline
button
code
```

### AI rules

-   Never choose font sizes randomly.
-   Do not use more than 2 font families unless explicitly required.
-   Establish one primary typeface and optionally one display/mono face.
-   Use weight to establish hierarchy before adding color.
-   Avoid excessively bold body copy.
-   Avoid tiny text for important information.
-   Keep heading line-height tight and body line-height comfortable.
-   Do not make every heading huge.

------------------------------------------------------------------------

# 04 --- SPACING & GRID

## Original blueprint rules --- PRESERVE

Use a **4px base unit**. Every margin, padding, and gap should normally
be a multiple of 4.

### Spacing scale

``` text
space-1   4px
space-2   8px
space-3   12px
space-4   16px
space-6   24px
space-8   32px
space-12  48px
space-16  64px
```

### Grid

``` text
Columns: 12
Gutter: 16–24px
Margin: 24–48px
```

## Expanded layout rules

Use spacing hierarchically:

``` text
4px   micro relationship
8px   tight relationship
12px  compact relationship
16px  standard component spacing
24px  section/component separation
32px  major grouping
48px  section spacing
64px+ page-level breathing room
```

### AI rules

-   Do not eyeball spacing.
-   Prefer existing spacing tokens.
-   Do not randomly mix 13px, 17px, 21px, etc.
-   Small elements can use tighter spacing; page sections need larger
    separation.
-   Related content should be closer than unrelated content.

------------------------------------------------------------------------

# 05 --- CONTAINER & PAGE LAYOUT

Use a predictable page shell.

``` text
App Shell
├── Navigation / Sidebar
├── Header
└── Main
    ├── Page Header
    ├── Content
    └── Secondary / Supporting content
```

### Recommended principles

-   Center content when appropriate.
-   Use a sensible max-width instead of letting content stretch
    indefinitely.
-   Maintain consistent page padding.
-   Align major elements to the same visual grid.
-   Avoid arbitrary left/right offsets.
-   Preserve whitespace deliberately.

### AI rule

Every page must have an identifiable layout hierarchy before individual
cards/components are generated.

------------------------------------------------------------------------

# 06 --- BORDER RADIUS

Create a small radius scale instead of arbitrary values.

``` text
radius-sm
radius-md
radius-lg
radius-xl
```

Use one dominant radius language across the product.

### AI rules

-   Do not mix pill-shaped, sharp, and highly rounded cards without a
    reason.
-   Pills are primarily for tags, compact statuses, and controls where
    appropriate.
-   Large cards should not automatically have extremely large radius.
-   Radius should communicate component hierarchy.

------------------------------------------------------------------------

# 07 --- BORDERS, SURFACES & ELEVATION

Use borders and surfaces to establish hierarchy.

``` text
surface-base
surface-subtle
surface-elevated
surface-overlay
```

### Rules

-   Prefer subtle borders over heavy outlines.
-   Use elevation sparingly.
-   Avoid stacking borders + shadows + gradients + glow simultaneously.
-   A component should have one primary separation mechanism.
-   Shadows should communicate elevation, not decoration.

------------------------------------------------------------------------

# 08 --- COMPONENT SYSTEM

## Original blueprint rules --- PRESERVE

Components are building blocks.

Every interactive component should account for:

``` text
default
hover
active
disabled
focus
```

### Original component groups

**Buttons** - Primary - Secondary - Ghost - Destructive - Small -
Medium - Large

**Inputs** - Email - Name - etc.

**Cards** - Title - Description - Action

**Badges** - New - Active - Pending - Error - Default - Disabled

## Expanded component state matrix

``` text
default
hover
pressed / active
focus-visible
disabled
loading
selected
invalid
success
warning
error
readonly
```

Not every component needs every state, but every relevant state must be
intentionally designed.

------------------------------------------------------------------------

# 09 --- BUTTONS

### Variants

``` text
primary
secondary
outline
ghost
destructive
link
icon
```

### Sizes

``` text
sm
md
lg
icon
```

### Rules

-   One primary action per visual region whenever possible.
-   Primary buttons should visually dominate secondary actions.
-   Do not use multiple competing primary buttons.
-   Destructive actions must be visually and semantically clear.
-   Disabled is not the same as loading.
-   Loading must communicate that the action is being processed.
-   Icon-only buttons need accessible labels/tooltips.

------------------------------------------------------------------------

# 10 --- FORM CONTROLS

Components:

``` text
Input
Textarea
Select
Combobox
Checkbox
Radio
Switch
Slider
Date Picker
OTP
```

### Required considerations

``` text
label
placeholder
helper text
error text
required indicator
disabled
readonly
focus
validation
loading
```

### AI rule

Never communicate validation using color alone. Pair color with text,
iconography, or another clear signal.

------------------------------------------------------------------------

# 11 --- CARDS & CONTENT BLOCKS

A card should have a reason to exist.

Possible anatomy:

``` text
Card
├── Eyebrow / Label
├── Title
├── Description
├── Content
└── Action
```

### Anti-slop rule

Do not put every piece of content inside a floating rounded rectangle.

Use cards only when grouping, hierarchy, scanning, or interaction
benefits from the container.

------------------------------------------------------------------------

# 12 --- NAVIGATION

Possible patterns:

``` text
Top Navigation
Sidebar
Tabs
Breadcrumbs
Pagination
Navigation Menu
Command Menu
```

### Rules

-   Navigation hierarchy must be immediately understandable.
-   Selected state must be distinguishable without relying only on
    color.
-   Keep icon usage consistent.
-   Do not create excessive nested navigation.
-   Mobile navigation must be intentionally redesigned, not merely
    squeezed.

------------------------------------------------------------------------

# 13 --- OVERLAYS & TEMPORARY UI

Components:

``` text
Dialog
Drawer
Sheet
Popover
Dropdown Menu
Tooltip
Toast
Context Menu
Command Menu
```

### Rules

-   Use modal dialogs for tasks requiring attention.
-   Use popovers for contextual controls.
-   Use tooltips for supplementary information, not essential content.
-   Menus should contain actions, not paragraphs.
-   Toasts should not be the only place critical information exists.
-   Manage focus and keyboard interaction correctly.

------------------------------------------------------------------------

# 14 --- DATA & DASHBOARDS

Components/patterns:

``` text
Table
Data Table
Chart
Progress
Stats
Filters
Search
Pagination
```

### Rules

-   Prioritize scanability.
-   Align numbers consistently.
-   Avoid excessive decoration around metrics.
-   Use charts only when visualization improves understanding.
-   Keep chart colors semantically consistent.
-   Provide empty, loading, and error states.

------------------------------------------------------------------------

# 15 --- EMPTY / LOADING / ERROR STATES

Never design only the happy path.

Every meaningful data-driven view should consider:

``` text
Loading
Empty
Error
Partial data
Success
```

### Empty state

``` text
Illustration/icon — optional
Title
Explanation
Primary action
Optional secondary action
```

### Loading

Prefer skeletons when layout stability matters.

### Error

Explain:

1.  What happened
2.  What the user can do
3.  How to retry/recover

------------------------------------------------------------------------

# 16 --- ICONOGRAPHY

## Original blueprint rules --- PRESERVE

Icons should be consistent in:

-   style
-   weight
-   size

Pick one icon library and stick with it.

### Original icon sizes

``` text
16px — Inline
20px — Default
24px — Navigation
32px — Feature
48px — Hero
```

### Original style rules

``` text
2px stroke weight
Rounded caps & joins
Optical alignment on grid
24×24 default bounding box
Use currentColor for fills
```

### Original recommended sets

``` text
Lucide
Phosphor
Heroicons
Radix Icons
```

### Original accessibility rule

Even when the icon itself is 20px, the interactive area should be at
least 44×44px.

### AI rules

-   Do not mix icon libraries casually.
-   Do not use emoji as UI icons unless explicitly requested.
-   Use icon meaning consistently.
-   Never use an icon only because it fills empty space.

------------------------------------------------------------------------

# 17 --- MOTION & ANIMATION

## Original blueprint rules --- PRESERVE

Motion should bring UI to life without distracting from the task.

### Easing

``` text
ease-out     enter / appear
ease-in-out  move / resize
ease-in      exit / leave
```

### Duration scale

``` text
100ms — micro: hover, toggle, fade
200ms — small: button press, tooltip
300ms — medium: modal, dropdown
400ms — large: page transition, slide
500ms — XL: complex orchestration
```

### Original principles

**Purposeful** Guide attention and show relationships.

**Fast** Never block the user; the blueprint recommends 300ms max for
interactions.

**Natural** Use ease-out for enters and ease-in for exits.

## Expanded motion rules

-   Animate opacity and transform before expensive layout properties.
-   Avoid animations that delay task completion.
-   Respect `prefers-reduced-motion`.
-   Do not animate every element independently.
-   Use stagger only when it improves comprehension.
-   Avoid bouncing UI by default.
-   Motion should explain state change, hierarchy, or spatial
    relationship.

------------------------------------------------------------------------

# 18 --- RESPONSIVE DESIGN

Design behavior, not just breakpoints.

Consider:

``` text
Desktop
Tablet
Mobile
```

### Rules

-   Define what collapses.
-   Define what stacks.
-   Define what disappears.
-   Define what becomes scrollable.
-   Define what becomes a drawer/sheet.
-   Maintain tap target accessibility.
-   Do not simply shrink desktop UI.

### AI rule

Every major component must have an intentional responsive behavior.

------------------------------------------------------------------------

# 19 --- ACCESSIBILITY

Accessibility is part of the design system, not a final polish step.

### Minimum requirements

-   Semantic HTML
-   Keyboard navigation
-   Visible focus state
-   Accessible labels
-   Sufficient contrast
-   44×44px minimum practical touch target for interactive controls
-   Do not rely on color alone
-   Respect reduced motion
-   Form errors must be understandable
-   Images need appropriate alternative text

------------------------------------------------------------------------

# 20 --- DARK / LIGHT THEMING

Use semantic tokens rather than hard-coded colors.

A theme should change tokens, not require rewriting every component.

Example conceptual structure:

``` text
:root
  --background
  --foreground
  --primary
  --primary-foreground
  --border
  --ring

.dark
  --background
  --foreground
  --primary
  --primary-foreground
  --border
  --ring
```

This follows the same semantic-token principle used by modern
AI-friendly component systems such as shadcn/ui.

------------------------------------------------------------------------

# 21 --- COMPONENT COMPOSITION

Prefer:

``` text
Primitive → Compound Component → Pattern → Page
```

Example:

``` text
Button
↓
Dialog
↓
Confirmation Dialog Pattern
↓
Delete Account Page
```

### AI rule

Do not create a giant component containing unrelated UI.

Break reusable behavior into composable pieces.

------------------------------------------------------------------------

# 22 --- AI-SLOP PREVENTION

This section is specifically for vibecoding.

### NEVER

-   Random gradients
-   Excessive glassmorphism
-   Excessive glowing borders
-   Huge hero headings everywhere
-   Every section inside a card
-   Random rounded corners
-   Random shadows
-   Random icon choices
-   Excessive badges
-   Fake dashboard statistics
-   Decorative charts with no purpose
-   Arbitrary spacing
-   Arbitrary font sizes
-   Excessive purple/blue gradient aesthetics just because they look
    "AI"
-   Repeated identical cards when information architecture does not
    justify them
-   Huge empty areas used only to make the page look premium
-   Overuse of animations
-   Every element floating independently
-   Unnecessary pills
-   Emoji replacing real UI icons

### DO

-   Establish hierarchy first.
-   Use a small, coherent token system.
-   Reuse components.
-   Create meaningful grouping.
-   Use whitespace intentionally.
-   Keep decoration subordinate to content.
-   Let typography do much of the visual work.
-   Use contrast and alignment to create hierarchy.
-   Prefer restraint.

------------------------------------------------------------------------

# 23 --- VISUAL HIERARCHY CHECK

Before finalizing a page, ask:

``` text
What is the first thing I see?
What is the primary action?
What is secondary?
What information belongs together?
Where should the eye move next?
What can be removed?
```

If everything looks important, nothing is important.

------------------------------------------------------------------------

# 24 --- DESIGN CONSISTENCY CHECK

Verify:

``` text
[ ] Same spacing scale
[ ] Same radius language
[ ] Same typography scale
[ ] Same icon family
[ ] Same border treatment
[ ] Same button hierarchy
[ ] Same input treatment
[ ] Same focus treatment
[ ] Same semantic colors
[ ] Same motion language
[ ] Same responsive principles
```

------------------------------------------------------------------------

# 25 --- PAGE-BUILDING WORKFLOW FOR AI

When asked to create a page:

### Step 1 --- Understand content

Identify:

-   user goal
-   primary action
-   secondary actions
-   information hierarchy
-   states
-   responsive needs

### Step 2 --- Select patterns

Reuse existing:

-   navigation
-   page header
-   cards
-   forms
-   tables
-   dialogs
-   feedback states

### Step 3 --- Apply foundations

Apply:

-   color tokens
-   typography scale
-   spacing scale
-   grid
-   radius
-   borders
-   elevation

### Step 4 --- Define states

For every interactive element:

``` text
default
hover
active
focus
disabled
loading
error / selected where relevant
```

### Step 5 --- Responsive pass

Explicitly decide desktop/tablet/mobile behavior.

### Step 6 --- Motion pass

Add only purposeful transitions.

### Step 7 --- Anti-slop audit

Remove unnecessary decoration and invented patterns.

------------------------------------------------------------------------

# 26 --- AI IMPLEMENTATION RULES

When coding:

1.  Reuse existing components before creating new ones.
2.  Reuse existing tokens before inventing values.
3.  Keep component APIs predictable.
4.  Keep styling centralized where practical.
5.  Do not hard-code repeated visual values.
6.  Use semantic CSS variables/tokens.
7.  Keep responsive rules close to component behavior.
8.  Preserve accessibility.
9.  Preserve existing design language when modifying a project.
10. Do not introduce a new UI library merely to solve one component.
11. Do not mix component libraries without an explicit reason.
12. Do not rewrite unrelated parts of the application.

------------------------------------------------------------------------

# 27 --- RECOMMENDED TOKEN ARCHITECTURE

``` text
tokens/
├── colors
├── typography
├── spacing
├── radius
├── shadows
├── borders
├── motion
├── breakpoints
└── z-index
```

Semantic layer:

``` text
primitive token
      ↓
semantic token
      ↓
component token
      ↓
component
      ↓
page
```

Example:

``` text
indigo-500
   ↓
brand-primary
   ↓
button-primary-background
   ↓
Button
```

This makes global visual changes safer.

------------------------------------------------------------------------

# 28 --- REFERENCE IMPLEMENTATION DIRECTION

For AI-assisted React/Tailwind projects, a shadcn-style architecture is
a strong reference because its components are open code, composable,
customizable, and explicitly designed to work well with AI models.

Reference concepts:

``` text
components/ui/
components/
lib/
styles/
```

Keep primitives separate from page-specific compositions.

Use semantic theme variables rather than scattering raw colors
throughout components.

------------------------------------------------------------------------

# 29 --- ORIGINAL BEST PRACTICES --- PRESERVE

### DO

-   Use consistent spacing.
-   Limit the color palette.
-   Use a type scale.
-   Document component states.
-   Use semantic color tokens.

### DON'T

-   Eyeball spacing randomly.
-   Use every color you like.
-   Use arbitrary font sizes.
-   Design only the happy path.
-   Hardcode hex values.

------------------------------------------------------------------------

# 30 --- DESIGN SYSTEM CHECKLIST --- ORIGINAL + EXPANDED

## Foundations

``` text
[ ] Define color palette
[ ] Define neutral scale
[ ] Define semantic colors
[ ] Set typography scale
[ ] Set font weights
[ ] Set line heights
[ ] Establish spacing system
[ ] Establish grid
[ ] Establish containers
[ ] Establish breakpoints
[ ] Choose icon library
[ ] Define icon sizing
[ ] Define radius scale
[ ] Define border rules
[ ] Define elevation/shadows
```

## Components

``` text
[ ] Button
[ ] Input
[ ] Badge
[ ] Card
[ ] Select
[ ] Checkbox
[ ] Radio
[ ] Switch
[ ] Tabs
[ ] Tooltip
[ ] Dropdown
[ ] Dialog
[ ] Drawer
[ ] Toast
[ ] Table
[ ] Navigation
[ ] Sidebar
[ ] Skeleton
[ ] Empty state
[ ] Error state
```

## States

``` text
[ ] Default
[ ] Hover
[ ] Active
[ ] Focus
[ ] Disabled
[ ] Loading
[ ] Selected
[ ] Invalid
[ ] Success
[ ] Warning
[ ] Error
[ ] Empty
```

## Documentation

``` text
[ ] Usage guidelines
[ ] Component anatomy
[ ] Props/variants
[ ] Responsive rules
[ ] Accessibility rules
[ ] Code examples
[ ] Naming conventions
[ ] Contribution rules
```

## Motion & Polish

``` text
[ ] Easing curves
[ ] Duration scale
[ ] Interaction transitions
[ ] Loading behavior
[ ] Page transitions where useful
[ ] Reduced-motion behavior
[ ] Dark/light theme
```

------------------------------------------------------------------------

# 31 --- FINAL AI INSTRUCTION

When generating UI from this document:

> Build from the design system, not from isolated visual guesses.
>
> Reuse tokens, components, patterns, spacing, typography, iconography,
> and motion rules.
>
> Prefer consistency over novelty.
>
> Prefer hierarchy over decoration.
>
> Prefer semantic tokens over raw values.
>
> Define states rather than designing only the default state.
>
> Design responsive behavior intentionally.
>
> Avoid AI-generated visual clichés and unnecessary decoration.
>
> If an existing component or pattern can solve the problem, reuse it.
>
> If a new pattern is genuinely necessary, make it feel native to the
> existing system.
>
> Before finishing, audit the UI for spacing consistency, typography
> hierarchy, component consistency, accessibility, responsive behavior,
> and AI-slop.

------------------------------------------------------------------------

# 32 --- SOURCE PRESERVATION NOTE

The original Design System Blueprint supplied as the basis for this
document contains 11 pages covering:

-   Introduction / definition of a design system
-   Color System
-   Typography Scale
-   Spacing & Grid
-   UI Components
-   Icons & Iconography
-   Motion & Animation
-   Do's & Don'ts
-   Design System Checklist
-   Design-system content reference

This expanded version **does not replace those foundations**. It
preserves them and adds implementation-oriented rules for AI-assisted
frontend development.
