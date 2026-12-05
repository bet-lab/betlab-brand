# Shoelace 2.20.1

The files here are copied unchanged from the `cdn/` folder of the npm package `@shoelace-style/shoelace`
2.20.1 (MIT licence, see `LICENSE.md`): `themes/light.css` and the five components the editor uses —
`radio-group`, `radio-button`, `button`, `tooltip`, `alert` — with the `chunks/` they import (about 240 KB
in all). Nothing else is copied, so components outside this list are not available.

The editor uses them for the segmented choices (weight presets, size cut, PNG height), the action buttons,
swatch tooltips and the short notices after copying or downloading. The page loads nothing from other origins.

To refresh: `npm pack @shoelace-style/shoelace@<version>` into an empty folder, unpack it, and copy each
component file under `cdn/components/<name>/<name>.js` together with every `cdn/chunks/` file it imports
(follow the relative `import` statements), plus `cdn/themes/light.css` and `LICENSE.md`.
