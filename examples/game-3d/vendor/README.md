# vendor/

Empty on purpose. `index.html` loads three.js from a CDN through an import map, so the game needs a
network connection on first load. Vendoring it (download the pinned build here and point the import map
at `vendor/three.module.js`) is one of the acceptance criteria in TASKS.md: an offline-capable game must
not depend on a CDN.
