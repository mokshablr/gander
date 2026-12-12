# Binder identity

- App name: Binder.
- Maintainer: shashwat42.
- Application ID and namespace: `io.github.shashwat42.binder`.
- Colors: blue `#0861BD`, white, pale blue `#D6E7FF`, navy goose `#1C2939`.
- Mark: the original left-facing Gander goose inside a spiral-bound file.

`binder-concept.png` is the approved direction mockup, created with the built-in image
creation tool. Prompt: preserve the original dark goose, white cheek and eye; place it
inside a white spiral binder with blue accents; show launcher, themed icon and Binder wordmark.
The shipping graphics are editable SVG paths traced directly from the approved reference,
with attribution retained. No raster image is embedded in the SVGs. `binder-icon.svg` and `binder-themed.svg` preview them.
Android's themed icon uses alpha only and takes its actual colors from the launcher.

Run `/usr/bin/python3 scripts/make-brand-assets.py` with PyGObject (librsvg 2) and pycairo
to regenerate Android vectors, wordmark, and PNG/SVG exports. The rounded wordmark is traced from the reference; no font is added to the app. Generated paths
are checked in, so app builds do not require these design tools.

Legacy screenshots and media elsewhere in `docs/` and `fastlane/` show upstream Gander.
They must be recaptured from Binder before store submission or a public marketing launch.

The approved reference is `binder-reference.png`. To deliberately retrace it, run
`python scripts/trace-brand-reference.py` (Pillow required), then export with the command
above. `binder-launcher.svg`, `binder-themed.svg`, `binder-lockup.svg`, and
`binder-wordmark.svg` preserve the variants shown on that sheet. Review renders before
accepting a retrace: raster antialiasing and gradients cannot be represented pixel-for-pixel
by a small set of editable vector shapes.
