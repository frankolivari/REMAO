# Techniques

## The `Lienzo` helper

A drawing collects its `<defs>` (gradients, clip paths, blur filters) in a `Lienzo` with a unique id prefix.

- `lz.lin(stops, [x1,y1,x2,y2])` / `lz.rad(stops, cx, cy, r)`: gradients in bounding-box units.
- `lz.linU(...)` / `lz.radU(...)`: gradients in user space, so several shapes share one light.
- `lz.forma(d, { fill, capas, linea, w })`: base fill, then each layer `{ d, c, o, b }` (path, colour, opacity, blur 1..5)
  clipped to the shape, then the outline on top. This is the core of the airbrushed look.
- `lz.trazo(d, colour, width, opacity)`: interior lines (folds, strands, grooves).
- `lz.destello(x, y, r)`: four-point sparkle with a halo.
- Blur levels: 1 = 1.4, 2 = 3, 3 = 6, 4 = 11, 5 = 20 (stdDeviation in user units of a 600x900 figure).

## Skin

Base `#fde8da`, shadow `#f1bfa6`, deep shadow `#e2a28a`, blush `#f59a9a`, line `#8a5240`.
Layers: shadow under the bangs/hat (blur 3), shadow on the side away from the light (blur 4), neck shadow under the chin
(hard, blur 1), a faint white bounce on the lit cheek. Blush: blurred ellipse plus 2-3 short diagonal hatch lines.

## Eyes (relative to the eye centre, mirror with scale(-1 1))

1. Sclera almond, white, with a lilac-grey shadow under the upper lid (blur 2).
2. Iris clipped to the sclera: radial gradient dark (top) -> mid -> light (bottom), plus a dark band under the lid.
3. Pupil, darker; a light crescent at the bottom of the iris.
4. Highlights: big white ellipse upper-left, small one lower-right, a dot.
5. Upper lash: a filled tapered shape, thick at the outer corner with one or two flicks. Lower lash: thin, partial.
6. Eyebrow: tapered stroke in a dark shade of the hair colour.

## Hair

- Draw the back mass first, then side locks, then front bangs, each as pointed locks (`L`/`Q` zig-zags or S-curved locks).
- Fill with a user-space gradient light (crown) -> base -> dark (tips), line in a dark hair shade.
- Shadow layer under the hat/brim; a sheen band (light, blur 1-2) curving across the crown; 3-6 strand `trazo`s.
- Spiky heroes: 9-14 bangs points of varied length. Soft heroines: wide S-curved locks with a few thin flyaways.

## Metal

Silver: `#ffffff -> #dfe6f1 -> #a9b5c9 -> #6f7c96`, line `#5d5470`. Gold: `#fff6c8 -> #f6cf5a -> #d8962c -> #9c5c1c`,
line `#7a4a1e`. Add a white specular streak along the lit edge (blur 1), a dark core on the far side (blur 3), engraved
grooves as `trazo`s, rivets as small circles with a white dot, and trims of the other metal on plate edges.

## Cloth and leather

Cloth: base + broad shadow on the far side + fold shadows as thin long blurred shapes from seams + a light along the near
edge. Hems get a contrasting trim. Leather: warm browns, stitched seams (dashed `trazo`), worn highlights.

## Gems, magic and wings

Gems: radial gradient with a dark rim, a sharp white highlight and a small coloured glow (blur 3). Magic: layered blurred
glows in the element colour plus sparkles. Feathered wings: overlapping rows of rounded feathers, white with sky-blue
shadows, a rim of light along the top.

## Render-and-compare loop

Serve the site folder statically and render with Playwright (Chromium is preinstalled):

```python
pg.goto('http://127.0.0.1:8096/site/index.html')
pg.evaluate("async () => { const m = await import('/site/arte/personajes.js?v=' + Date.now());"
            " document.body.innerHTML = m.personaje('warrior'); }")
pg.screenshot(path='pj.png')
```

Look at the result next to the reference every iteration. Ask: is the silhouette readable at 120px? Are there flat areas?
Do the values separate face, body and weapon? Is the line weight varied? Then export at 2x to PNG and convert to WebP
with Pillow (`Image.save(..., 'WEBP', quality=88)`) for the web.

## Raster finish (what makes it read as painted)

Render the SVG at 2x with a transparent background, then in Pillow/numpy:

1. **Outer contour**: dilate the hard alpha (MaxFilter 5) minus itself, filled in dark brown (`#4a2c28`), composited
   under the figure. Thick line outside, thin lines inside: the anime key-art look.
2. **Rim light**: alpha minus alpha shifted down-left by a few pixels, blurred, in pale blue-white on top.
3. **Bloom**: the bright areas (>200) blurred (radius ~14) and screen-blended at ~35 %.
4. **Colour grade**: shadows slightly cooler, highlights slightly warmer, a very fine grain.
5. **Clean edges**: zero alpha below ~10 and fade alpha within ~24 px of the frame, or blurred halos touching the edge
   leave a visible rectangle on flat page backgrounds.
6. **Cel edge on cloth**: gradient stops `claro 0 / base .3 / base .58 / shade .64 / oscuro 1` give a defined shadow
   shape instead of a plain gradient. Hair gets an "angel ring" highlight band across all locks.
