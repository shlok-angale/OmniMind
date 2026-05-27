---
name: Cyber-Precision Modernism
colors:
  surface: '#071424'
  surface-dim: '#071424'
  surface-bright: '#2e3a4b'
  surface-container-lowest: '#030f1e'
  surface-container-low: '#101c2c'
  surface-container: '#142031'
  surface-container-high: '#1f2b3c'
  surface-container-highest: '#2a3547'
  on-surface: '#d7e3fa'
  on-surface-variant: '#b9cacb'
  inverse-surface: '#d7e3fa'
  inverse-on-surface: '#253142'
  outline: '#849495'
  outline-variant: '#3a494b'
  surface-tint: '#00dbe7'
  primary: '#e1fdff'
  on-primary: '#00363a'
  primary-container: '#00f2ff'
  on-primary-container: '#006a71'
  inverse-primary: '#00696f'
  secondary: '#f5fff3'
  on-secondary: '#00391b'
  secondary-container: '#2dff93'
  on-secondary-container: '#00723d'
  tertiary: '#fff6e4'
  on-tertiary: '#3b2f00'
  tertiary-container: '#fed83a'
  on-tertiary-container: '#725e00'
  error: '#ffb4ab'
  on-error: '#690005'
  error-container: '#93000a'
  on-error-container: '#ffdad6'
  primary-fixed: '#74f5ff'
  primary-fixed-dim: '#00dbe7'
  on-primary-fixed: '#002022'
  on-primary-fixed-variant: '#004f54'
  secondary-fixed: '#5dff9e'
  secondary-fixed-dim: '#00e37f'
  on-secondary-fixed: '#00210d'
  on-secondary-fixed-variant: '#00522a'
  tertiary-fixed: '#ffe173'
  tertiary-fixed-dim: '#e8c423'
  on-tertiary-fixed: '#221b00'
  on-tertiary-fixed-variant: '#554500'
  background: '#071424'
  on-background: '#d7e3fa'
  surface-variant: '#2a3547'
typography:
  display-lg:
    fontFamily: Inter
    fontSize: 48px
    fontWeight: '700'
    lineHeight: '1.1'
    letterSpacing: -0.02em
  headline-md:
    fontFamily: Inter
    fontSize: 24px
    fontWeight: '600'
    lineHeight: '1.2'
    letterSpacing: -0.01em
  body-base:
    fontFamily: Inter
    fontSize: 16px
    fontWeight: '400'
    lineHeight: '1.6'
    letterSpacing: '0'
  code-sm:
    fontFamily: JetBrains Mono
    fontSize: 14px
    fontWeight: '400'
    lineHeight: '1.5'
  label-caps:
    fontFamily: JetBrains Mono
    fontSize: 12px
    fontWeight: '600'
    lineHeight: '1'
    letterSpacing: 0.1em
rounded:
  sm: 0.125rem
  DEFAULT: 0.25rem
  md: 0.375rem
  lg: 0.5rem
  xl: 0.75rem
  full: 9999px
spacing:
  unit: 8px
  container-padding: 24px
  gutter: 16px
  section-gap: 48px
---

## Brand & Style

The design system is engineered to evoke a sense of high-performance intelligence and surgical precision. It targets an audience of elite developers and technical architects who demand a "pro-hacker" aesthetic without the visual clutter of traditional gaming interfaces. The personality is intellectual, cold-calculated, and authoritative, yet highly accessible through refined ergonomics.

The aesthetic fuses **Glassmorphism** with **Tech-Noir Minimalism**. It utilizes translucent layers to create a sense of depth and hierarchy, simulating a heads-up display (HUD). The UI is characterized by ultra-thin 1px strokes, subtle bioluminescent glows, and a background grid system that suggests a structured, underlying logic. The emotional response is one of deep focus, empowerment, and cutting-edge capability.

## Colors

The color palette is built on a foundation of "Void Space" blacks and "Deep Sea" navies. The primary background is a pitch-black (#050505) to ensure maximum contrast for code and critical data. Surface containers utilize a deep navy (#0A0F1E) to differentiate between the environment and the workspace.

Accent colors are strictly reserved for interactivity and state signaling. **Neon Cyan** acts as the primary action color, representing the AI's active presence and "thought" processes. **Emerald Green** is used for secondary actions, success states, and stable system health. Neutral tones are kept cool and desaturated to ensure they do not compete with the bioluminescent accents. Syntax highlighting follows a high-contrast scheme optimized for long-duration coding sessions in dark environments.

## Typography

This design system employs a dual-typeface strategy to balance modern professionalism with technical utility. **Inter** is the primary sans-serif for UI elements, headings, and body copy, chosen for its exceptional legibility and neutral, high-tech character.

**JetBrains Mono** is utilized for all code blocks, data points, and technical labels. This reinforces the "pro-hacker" aesthetic and provides the necessary monospaced precision for reading complex logic. Headlines should use tighter letter-spacing to appear more engineered, while technical labels use expanded letter-spacing and uppercase styling to mimic machine-printed serials or terminal outputs.

## Layout & Spacing

The layout is governed by a **12-column fluid grid** with a strict 8px base unit. This ensures that every element aligns to a consistent rhythm, reflecting the structured nature of code. 

- **Desktop:** Features a sidebar-heavy layout to maximize horizontal space for code editors. Margins are fixed at 32px to provide breathing room.
- **Tablet:** Collapses sidebars into "drawers," utilizing a 24px gutter.
- **Mobile:** Moves to a single-column stack with 16px horizontal margins.

A defining feature of this design system is the **Background Grid Pattern**. A subtle, 1px dark-navy grid is visible across the base background layer, reinforcing the feeling of a digital blueprint. Elements should snap to these grid lines whenever possible to maintain visual rigor.

## Elevation & Depth

Hierarchy is achieved through **Tonal Layering and Glassmorphism** rather than traditional drop shadows.

1.  **Base Layer:** Pitch Black (#050505) with the subtle 1px grid pattern.
2.  **Surface Layer:** Deep Navy (#0A0F1E) with 40% opacity and a 12px backdrop blur. This creates the "frosted glass" effect.
3.  **Borders:** All elevated surfaces must have a 1px solid border. The border color is typically a slightly lighter navy (#1A213A) or, for active elements, a low-opacity Neon Cyan.
4.  **Glows:** High-priority elements (like active AI status or primary buttons) utilize a 0px blur, 4px spread "neon" outer glow in Cyan or Green. This glow should be subtle to avoid visual fatigue.

Shadows, if used, are extremely diffused and tinted with the accent colors (#00F2FF at 10% opacity) to suggest bioluminescence rather than a physical light source.

## Shapes

The design system utilizes a **Soft-Technical** shape language. Corners are kept relatively tight (4px for standard UI components) to maintain a crisp, engineered appearance. Large containers or cards may use 8px (rounded-lg) to soften the overall interface slightly and ensure it feels premium rather than aggressive. 

Interactive elements like tags and chips may use a full-pill radius to distinguish them from structural containers. However, the default should always lean towards sharp-but-refined corners to emphasize the "coding assistant" utility.

## Components

### Buttons
Primary buttons are solid Neon Cyan with pitch-black text. Secondary buttons utilize a 1px Neon Cyan border with a translucent background and no fill. All buttons feature a subtle outer glow on hover to indicate "power-up."

### Input Fields
Inputs are deep navy containers with a 1px border. Upon focus, the border transitions to Neon Cyan, accompanied by a soft cyan inner glow. Cursor cues and placeholder text use JetBrains Mono for a terminal-like feel.

### Cards & Code Blocks
Cards use the glassmorphic style (translucent navy + blur). Code blocks are nested within cards but use a darker, 100% opaque background to ensure zero distraction from syntax highlighting. A 1px vertical line "accent" in Neon Cyan should mark the active line of code.

### Chips & Status Indicators
Status indicators are small, circular bioluminescent "LEDs." For example, a pulsing green dot signifies the AI is ready, while a rotating cyan ring signifies "processing." Chips are pill-shaped with monospaced text, used for tags or language indicators.

### Navigation
The side navigation uses vertical icons with high-contrast active states. The active menu item is denoted by a 2px vertical "glow bar" on the left edge and a slight increase in the transparency of the background fill.