---
name: arte-qa
description: Reviews illustrations and web pages by rendering them and critiquing the result against a reference image and a checklist, then fixing the biggest problems first. Use after drawing or changing SVG art or a website section, when the user asks to "check", "review", "compare with the reference", or says the result looks simple, flat, cartoony or rushed.
---

# Render, compare, fix

1. Render the current state (Playwright screenshot at 1x; for art, a sheet with all characters side by side; for pages,
   desktop 1440, tablet 1024 and phone 390, light and dark).
2. Put the reference next to it and write down the five biggest differences, ordered by how much they hurt the overall
   impression. Typical order: silhouette and proportions, value structure (lights vs darks), flat areas and missing
   shading, line weight and colour, detail density, colour harmony, finishing effects.
3. Fix the first two, render again, repeat. Stop only when the art would not look out of place next to the reference.
4. For pages also check: no horizontal scroll (`document.documentElement.scrollWidth` equals the viewport), text
   contrast on images, focus visible, images lazy-loaded below the fold, nothing hidden until scroll.
5. Keep a short log of what changed and why, so the next pass does not undo it.
