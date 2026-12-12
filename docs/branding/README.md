# Binder identity

- App name: Binder; maintainer: shashwat42.
- Application ID and namespace: `io.github.shashwat42.binder`.
- Colors: blue `#0861BD`, white, pale blue, and a navy goose.
- Current artwork: `binder-master.png`, approved after assembling the binder back,
  goose, front cover, and binding as separate PNG components.

The goose peeks above the smaller back cover with the revised longer neck, whose base disappears behind the front,
and four connected spiral rings bind the covers. All variations keep the same four
rings and the same proportions. This supersedes the initial three-ring variants and
the earlier floating-neck design.

The color artwork is used directly, not redrawn as vector paths. Android uses padded
PNG foreground/monochrome resources and a cropped alpha-only notification icon.
The themed mask preserves the goose, outlines, badge and two lines; Android chooses
its actual colors from the user's wallpaper. The displayed themed PNG is a preview.
The original Gander goose attribution and MIT notices remain preserved.

Run `/usr/bin/python3 scripts/make-brand-assets.py` with Pillow, PyGObject/librsvg and
pycairo to regenerate Android resources, launcher/mask previews, color/inverse lockups,
store icon and press assets. Rendering tools are needed only for regeneration, not
for an Android build. The master color PNG is never modified by the exporter.

The `.svg` icon/lockup files are compatibility wrappers referring to neighboring PNGs;
they are not standalone vector artwork. The standalone wordmark lettering retains its
existing vector outlines and is unchanged. Keep wrapper files beside their PNGs, or
use the PNGs directly. `binder-review.png` shows the current variations.

`binder-reference.png`, `binder-concept.png` and `components/` record design history.
The old `trace-brand-reference.py` is only for the historical reference board and
writes to `legacy-reference/`, preventing accidental replacement of approved assets.
Legacy Gander screenshots elsewhere in the repository are not current Binder captures.
Recapture them before store submission or marketing publication.
