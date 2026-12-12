# Binder

![Binder icon](docs/branding/binder-icon.png)

**Your files, together.** Binder is an independent, open-source Android file viewer,
maintained by [shashwat42](https://github.com/shashwat42) and based on
[Gander](https://github.com/mokshablr/gander) by Arjun Maniyani and contributors.
It opens documents locally, without internet access, ads, analytics, or broad storage permissions.

Binder is under development. The existing version numbers and historical release notes
are inherited from Gander; they do not indicate a published Binder release.
There is no Binder Google Play listing or published signing fingerprint configured yet.

## What it opens

- PDF; Word (`.docx`, `.doc`, `.docm`, `.dotx`); OpenDocument and Rich Text.
- Excel and OpenDocument spreadsheets, CSV, and PowerPoint OOXML presentations.
- EPUB books without DRM, Markdown, saved HTML, text and code.
- Images, local audio and video, ZIP archives, STL models, and text DXF drawings.

See the in-app File types page for the complete list. Legacy binary `.ppt`, binary
DXF, and DRM-protected books remain unsupported. Format fidelity and codec support vary.

## Android compatibility and privacy

Android 8.0 (API 26) or later. Some renderers require a recent Android System WebView:
PDF 125, Markdown 93, and Word 80. The inherited isolated PDF fallback is available on
supported Android/WebView combinations; see [architecture](docs/ARCHITECTURE.md).

Files are opened through the system picker, folder grants, Open with, or Share.
Binder declares no INTERNET or broad storage permission. Bundled document viewers run
inside a restricted WebView. [Privacy policy](docs/privacy.html).

Application ID: `io.github.shashwat42.binder` (debug: `io.github.shashwat42.binder.debug`).
Binder and Gander install separately; their app data and folder grants are independent.

## Build

Use JDK 21 and Android SDK platform 36 with the repository's Gradle wrapper.

```sh
./gradlew assembleDebug
./gradlew binderDebugApk
./gradlew binderReleaseApk
```

The named copies are written to `app/build/outputs/binder/debug/` and
`app/build/outputs/binder/release/`. Release output is labelled `-unsigned` without a key.
Debug APKs use Android's debug signing and must not be distributed as production releases.

For independent release signing, create and securely back up your own key at
`keystore/binder.jks`, alias `binder`. Put `BINDER_STORE_PASSWORD` and optionally
`BINDER_KEY_PASSWORD` in your user-level `~/.gradle/gradle.properties`, never in this repo.
The key password defaults to the supplied store password. No signing key is included or generated.
A Binder release cannot update an installed Gander APK; future Binder updates need the same
application ID and signing key, plus an increased version code.

## Development and checks

Branches: `main` for stable releases, `development` for integration,
`feature/*` for features, and `fix/*` for fixes. This foundation work is on `feature/binder`.

```sh
./gradlew testDebugUnitTest ktlintCheck lintDebug
pytest tests/viewer
./gradlew connectedDebugAndroidTest
```

See [contributing](CONTRIBUTING.md) for test prerequisites, fixture rules, and format additions.
GitHub Actions checks pull requests and pushes to `main` and `development`, uploads a debug
APK, and builds an unsigned release when no key is present. Device tests run nightly,
on `v*` tags, and manually. Signing and GitHub Release publishing are manual for now.

## Branding and provenance

The logo keeps the original Gander goose, adapted inside a spiral binder.
The blue-and-white launcher, themed and notification icons, wordmark, and store icon are
built by `scripts/make-brand-assets.py` using Python, PyGObject/librsvg, and pycairo.
[Brand assets](docs/branding/README.md). Historical Gander screenshots, promo material, and
fixture content are retained as upstream reference material, not represented as new Binder captures.

## License and attribution

[MIT](LICENSE), original copyright © 2026 Arjun Maniyani. Binder is independently maintained
by shashwat42. Credit to Gander and its contributors is retained in the app's About screen
and bundled licence page. Third-party libraries retain their own licenses; see
[vendored libraries](docs/VENDORED.md) and `app/src/main/assets/licences.md`.
