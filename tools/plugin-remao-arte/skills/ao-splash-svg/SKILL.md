---
name: ao-splash-svg
description: Paints anime splash-art illustrations in hand-written SVG in the Angels Online / Myth Angels Online key-art style - warm brown line art, airbrushed soft shading, glossy metal, big detailed eyes, spiky layered hair, sky-and-cherry-blossom backgrounds, sparkles and petals. Use when asked to draw or improve characters, classes, armour sets, weapons, pets, key art, splash art, hero art or backgrounds "in the AO style", "like the splash arts", "less cartoony", "more developed", or for the REMAO website art.
---

# AO splash art in SVG

Paint original illustrations that read as official Angels Online key art, not as flat vector clip-art. Never trace or copy
game assets; draw everything from scratch.

## The target look (study before drawing)

- **Line**: warm dark brown (`#6a3f2c`), never black. Outer contour 2.4-3px at a 600x900 figure, inner detail 1.4-2px and
  lighter. Hair and metal get *coloured* lines (a dark shade of their own colour). Lines thin out or vanish where light hits.
- **Shading**: flat base + soft airbrushed shadows and highlights, clipped to each shape. Two shadow steps (a soft broad
  one and a sharper core one), one bounce light near the edge opposite the light, and crisp white speculars only on metal,
  eyes, lips of armour plates and hair sheen.
- **Light**: one warm key light from the top-left, bright sky fill; a bloom glow where light is strongest.
- **Proportions**: about three heads tall for heroes (head = one third), big expressive face, small chin, large hands
  and gauntlets, chunky boots. Not chibi-round: give jaw, shoulders, waist and knees real shape.
- **Detail density**: hair in 12-20 separate locks with strand lines and a sheen band; armour in layered plates with rivets,
  trims, engraved grooves and gems; cloth with folds, seams and hems; straps and buckles. Flat areas larger than a palm
  are a defect.
- **Palette**: saturated but soft. Sky blue, cloud white, cherry pink, cream, gold accents; each character keeps one
  signature colour and one accent.
- **Composition**: diagonal, layered depth, overlapping figures, foreground figures cropped by the frame, background
  softened and lighter (atmospheric perspective), sparkles (four-point stars) and drifting petals.

## Workflow

1. **Plan the figure** in a short note: class, signature colour, silhouette idea (weapon shape, cape, wings, hat), pose
   (contrapposto, weapon diagonal, one hand doing something), expression. Check the silhouette alone is recognisable.
2. **Block in** with the `Lienzo` helper (see `references/tecnicas.md`): every part is `lz.forma(path, {fill, capas, linea})`
   so it gets base + clipped soft layers + line in one call. Draw back-to-front: back hair, cape, back wing, legs, body,
   arms, weapon, hands, head, face, front hair, headgear, effects.
3. **Render and look** at 1x every few changes (`references/tecnicas.md` -> render loop). Compare side by side with the
   reference image the user gave. Fix the biggest problem first: silhouette, then proportions, then values, then detail.
4. **Add the second pass of detail**: strand lines, folds, rivets, engraving, rim light, bounce light, speculars, sparkles.
5. **Finish** with a light bloom and colour harmony check, then export (PNG/WebP at 2x) for the website.

## Hard rules

- Every visible part has at least one soft shadow layer and one light layer; metal has a hard specular line.
- No symmetric stiff T-pose: tilt the head, shift the hips, vary the arms.
- Eyes: sclera shape, gradient iris (dark top, light bottom), pupil, big highlight upper-left, small one lower-right, thick
  tapered upper lash with a flick, thin lower line, eyebrow. Never a plain ellipse.
- Hair: back mass, side locks and front bangs as separate pointed locks; gradient from light top to dark ends; a sheen
  band; 3-6 strand lines in a darker hair shade.
- Keep ids unique per drawing (`Lienzo` prefix) so several drawings can share a page.
- Keep the drawing code readable: one function per part, comments in the project's language.

## References

- `references/tecnicas.md` - the `Lienzo` helper, recipes for eyes, hair, skin, metal, cloth, gems, wings, effects, and the
  render-and-compare loop.
- `references/anatomia.md` - proportions, the base figure grid at 600x900, poses per class.
- `references/fondos.md` - painted skies, clouds, cherry trees, temples, atmospheric depth, sparkles and petals.
