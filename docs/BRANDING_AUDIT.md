# Branding audit

Reviewed 12 December 2026, including debug resources, release resources, source,
GitHub templates/workflows, current store metadata, documentation, capture helpers,
and the retained upstream media and fixtures.

## Corrected

- Removed debug-only launcher foreground, background, and adaptive-icon XML that
  overrode the current Binder artwork with the old goose-and-loose-files wireframe.
  Debug now inherits the shared color and themed icons, retaining its Binder debug label.
- Removed Gander's support email from all eight translated current store descriptions;
  their existing Binder issue-tracker link remains the support destination.
- Updated the bug-report version field and current capture/helper descriptions.
- Removed obsolete instructions to move the debug icon resources aside for screenshots.
- Updated current licence-page explanatory prose to name Binder as the bundling app,
  preserving the original Gander section, copyright statements, and license texts.
- Regenerated the social-preview PNG and current logo exports from the approved artwork.

## Intentionally retained

| Material | Why it remains |
| --- | --- |
| `LICENSE`, About credit, original-project section in `licences.md`, README and security/fork notes | Required licensing, authorship, and fork provenance; coexistence information names both apps. |
| `docs/VENDORED.md`, vendored libraries and `scripts/pptxjs.patch` | Dependency provenance and original upstream patch attribution/integrity. |
| Historical changelog entries and prior store changelogs | Accurate upstream release history. Binder starts at 1.0.0. |
| Fixtures and fixture generators, encrypted test documents/archives and their tests | Original sample content, metadata, archive comments and known test passwords must stay consistent. These are not production signing credentials. |
| Inherited test/corpus comments and historical measurement names | Original implementation history, reproducibility, and provenance; not displayed as app branding. |
| `docs/phone-home.html`, old screenshot-caption page, historical screenshots/demo and `gander-*` press assets | Preserved upstream reference material, explicitly labelled; excluded from the current Binder press kit. |
| Archived screenshot/film/store-art compositions | Original Gander marketing copy, narration, URLs and metrics, labelled as historical in `scripts/screenshots/README.md`. Rework before publishing as Binder marketing. |
| Early Binder concept/reference/component images | Design history; Android resources use the current master PNG only. |

## Validation and remaining work

Static resource-resolution checks confirm debug, release, round and themed launchers
use the shared Binder resources. Android XML parses; current listing translations retain
the expected paragraph structure and English fingerprint; the original license and all
bundled copyright statements are preserved. Python syntax and whitespace checks pass.

A fresh debug APK still needs to be built and installed to verify device behavior.
The previously downloaded CI artifact does not change when local source files change.
Local Android build validation awaits the JDK 21 and Android SDK 36 setup described in
`RELEASING.md`. Current historical store screenshots must be recaptured before publication.
