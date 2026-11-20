---
name: web-pro-polish
description: Brings a game or fan website to a professional, official-site finish - type pairing, button and panel styling, spacing scale, depth, imagery placement, motion and responsive checks. Use when the user says a site looks "simple", "simplón", "amateur", "rushed", "not professional", or asks to polish buttons, fonts, cards, layout or the overall finish of a website, especially MMO or anime game sites.
---

# Professional finish for game websites

Official game sites (MMO, anime RPG) look expensive because of a few consistent choices. Apply them deliberately.

## Typography

- One display face with character for titles and one clean text face. Avoid rounded "cute" text faces for body copy and
  avoid fantasy clichés used straight (Cinzel everywhere). Good pairs: a refined serif display (Cormorant, Marcellus,
  Philosopher, Shippori Mincho) with a neutral humanist sans (Inter Tight, Plus Jakarta Sans, Nunito Sans, Figtree).
- Set a real scale (for example 14 / 16 / 20 / 28 / 40 / 64 px), tight leading on titles (1.05-1.15), 1.6 on text,
  60-75 characters per line. Use weight and size for hierarchy, not colour alone.
- Titles can carry ornament: a thin gradient fill, a soft glow or a small wing/flourish divider, never all three.

## Buttons and controls

- Primary: a filled pill or softly rounded rectangle with a vertical gradient, an inner top highlight
  (`inset 0 1px 0 rgba(255,255,255,.5)`), a coloured soft shadow and a 1px border one step darker than the fill. No thick
  cartoon outlines, no hard offset drop shadows.
- Secondary: glassy (`backdrop-filter: blur`) or outlined with 1px semi-transparent borders.
- Hover: slight lift (1-2px) and brighter glow; active: press down. Focus: a visible ring that fits the palette.
- Minimum 44px touch targets.

## Panels, cards and sections

- Prefer framed panels with a thin gradient border (1px), subtle inner glow and a soft large shadow over plain
  white boxes. Vary radius by hierarchy (large sections 24-32px, cards 16px, chips 999px).
- Alternate section backgrounds with painted art, soft gradients and decorative dividers (clouds, ornaments).
- Use the illustrations big: characters break the frame of their panel, overlap section edges, sit on painted grounds.

## Imagery

- Hero = key art: big illustration, title lockup, primary CTA, live status. Text sits on a gradient scrim for contrast.
- Every major section gets an image or illustration; feature lists get illustrated icons, not line icons.
- Export art as WebP at 2x, `loading="lazy"` below the fold, explicit width and height.

## Motion and polish

- One orchestrated entrance; subtle idle motion (floating, sparkles, petals) that pauses for `prefers-reduced-motion`.
- Check 1440, 1024 and 390 widths, light and dark, keyboard focus, and that no element causes horizontal scroll.
