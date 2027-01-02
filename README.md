<p align="center">
  <img src="docs/social-preview.png" alt="Gander: take a gander at any file. Open source Android file viewer for PDF, DOCX, XLSX, PPTX, JPG, MP4, MP3 and Markdown. 100% offline, 6 MB APK, zero permissions, no ads or trackers.">
</p>

<p align="center">
  <a href="https://play.google.com/store/apps/details?id=com.arjun.gander&listing=github"><img src="docs/play-badge.png" alt="Get it on Google Play" height="80" align="middle"></a>
  <a href="https://trendshift.io/repositories/98260"><img src="https://trendshift.io/api/badge/repositories/98260" alt="Trendshift: GitHub Trending, #8 Repository Of The Day" width="250" height="55" align="middle"></a>
</p>

# Gander 🪿

**Take a gander at any file.** A tiny, open source, fully offline **file viewer for Android** that opens
PDF, Word (`.docx`), Excel, PowerPoint (`.pptx`), photos, videos, audio, Markdown, text, code
and `.zip` archives in one app, with **zero permissions, no ads, no tracking and no internet
access at all**.

Follow [@ArjunManiyani](https://x.com/ArjunManiyani) on X for announcements, or grab the APK from [Releases](../../releases/latest).

**iPhone and iPad:** Gander is only on Android for now. If enough people
[sponsor it](https://github.com/sponsors/mokshablr), I'll port it to iOS. That needs Apple's
$99 a year developer membership, and an iPhone and an iPad to test on.

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Release](https://img.shields.io/github/v/release/mokshablr/gander)](../../releases/latest)
[![Downloads](https://img.shields.io/github/downloads/mokshablr/gander/total)](../../releases)
[![Build](https://img.shields.io/github/actions/workflow/status/mokshablr/gander/build.yml?branch=main)](../../actions)
![Min API](https://img.shields.io/badge/minSdk-26%20(Android%208)-brightgreen)

Every phone ships with a dozen half-viewers that bounce your documents to cloud services.
Gander is the opposite: one small APK (about 6 MB) that renders everything **on the device**.
It cannot phone home because it does not even hold the INTERNET permission.

**[arjun.maniyani.com/gander](https://arjun.maniyani.com/gander/)** &middot;
[Privacy policy](https://arjun.maniyani.com/gander/privacy.html)

<p align="center">
  <img src="docs/demo.gif" width="300" alt="Gander demo: thumbnail recents, folder browsing, PDF, Word, Excel and Markdown viewing">
</p>

## Screenshots

| Home: recents and folders | PDF | The same PDF, night mode |
| :---: | :---: | :---: |
| ![Recent files with thumbnail previews and granted folders](docs/screenshots/home.png) | ![PDF viewer rendering a site survey report with a photographic plate](docs/screenshots/pdf.png) | ![The same page with night mode on: the paper is black and the text white, the blue headings are still blue, and the photograph is left exactly as it was printed](docs/screenshots/pdf-night.png) |

| Photos | Word (.docx) | PowerPoint (.pptx) | Excel (.xlsx) |
| :---: | :---: | :---: | :---: |
| ![Full-size photo in the zoomable image viewer](docs/screenshots/photo.png) | ![Word document viewer](docs/screenshots/docx.png) | ![PowerPoint slides viewer](docs/screenshots/pptx.png) | ![Excel spreadsheet viewer with sheet tabs](docs/screenshots/xlsx.png) |

## Features

- **One viewer for everything**: documents, spreadsheets, slides, images, video, audio, Markdown, code, 3D models, CAD drawings
- **Opens `.zip` files**: a zip lists like a folder, and each file in it opens in its usual viewer, read straight out of the archive with nothing unzipped to the phone
- **Pinch zoom and smooth scrolling** everywhere, with deep zoom into huge photos (tiled decoding)
- **Recent files** with thumbnail previews (image, video frame, PDF first page)
- **Folder browsing** through one-time system grants, still without any storage permission. A folder can be searched by name, and its menu sorts its files by name, type, date or size, and filters them by kind. A file opened from a folder has Next file and Previous file, and a video or a track the player's own buttons, to go through the folder without going back to it
- **Share sheet and "Open with" integration**: share a file from any app (chat, mail, browser) into Gander, or tap it in a file manager
- **Find in document**: search inside PDF, Word, OpenDocument, Rich Text, every chapter of a book, every sheet of a workbook, slides, Markdown, text and code with match navigation
- **Select and copy text in a PDF**, and read one with a screen reader
- **Picks up where you left off**: a PDF or Word document reopens at the page you were reading, a book or any other document at the line, a deck at its slide and a spreadsheet where you had scrolled to, however you open it
- **Night mode for PDFs, Word documents and spreadsheets**: turns the page over for reading in the dark, keeping each colour's hue, turning scans and figures over with the text, and leaving photographs exactly as they were printed
- **Word documents in pages**: a file saved in Word shows its pages where Word ended them, each with its own page number, and a page counter and Go to page as a PDF has
- **Share and locate**: send the open file to any app, or jump to its folder in the file manager
- **Print**: a PDF prints exactly as it is, and a Word, OpenDocument or Rich Text file, a presentation, a Markdown file or a text file prints the way Gander shows it, a slide to a sheet, through Android's own print screen
- **Private by construction**: no permissions, no INTERNET, no analytics, no accounts, nothing leaves the phone
- **Checks its own promise**: the About screen asks Android what the app requests and shows you the answer, next to the full licence text for every bundled library
- **Modern Android**: Material 3, dark mode, edge to edge, works on Android 8.0+

## Supported formats

| Category | Formats | Renderer |
| --- | --- | --- |
| Documents | PDF | pdf.js, offline in a sandboxed WebView; on an older WebView, Android's own renderer in an isolated process |
| | Word `.docx` `.docm` `.dotx` | docx-preview, offline in a sandboxed WebView |
| | Word 97-2003 `.doc`, OpenDocument `.odt`, Rich Text `.rtf` | Gander's own readers, offline in a sandboxed WebView |
| Books | EPUB `.epub`, without DRM | Gander's own reader, offline in a sandboxed WebView |
| Spreadsheets | `.xlsx` `.xls` `.xlsm` `.xlsb` `.xltx` `.csv` `.ods` | SheetJS, offline; an Excel file with a password asks for it |
| Slides | PowerPoint `.pptx` `.ppsx` `.pptm` `.potx` | PPTXjs, offline |
| Photos | JPG, PNG, WebP, HEIC/HEIF, BMP | Tiled deep-zoom image view, EXIF aware |
| | GIF (animated), animated WebP and PNG, SVG, AVIF, ICO | WebView |
| Video | MP4, M4V, MOV, MKV, WebM, 3GP, AVI, FLV, MPEG-TS | Media3 ExoPlayer |
| Audio | MP3, M4A, AAC, FLAC, WAV, OGG, Opus, AMR | Media3 ExoPlayer |
| Markdown | `.md` rendered as formatted HTML, formulas included | marked + DOMPurify + KaTeX, offline |
| Web pages | `.html` `.htm`, without their scripts | DOMPurify, offline in a sandboxed WebView |
| Text and code | `.txt` `.json` `.xml` logs, subtitles (`.srt` `.vtt`), `.m3u` playlists, `.nfo`, most source files | Text viewer |
| Archives | `.zip` | Listed like a folder, entries opened in place |
| 3D models | STL `.stl`, binary and text | Gander's own WebGL viewer, offline |
| CAD drawings | DXF `.dxf`, saved as text | Gander's own viewer, offline |

An `.stl`, the file 3D printers take, opens as a solid you can turn with one finger and zoom
or move with two; a double tap puts it back. Its size in millimetres is shown underneath. A
phone can open models of up to about half a million triangles for each gigabyte of memory it
has.

A `.dxf`, the drawing CAD programs, laser cutters and CNC machines exchange, opens as the
drawing from above, fitted to the screen: lines, arcs, curves, hatching, text, dimensions and
blocks, in the drawing's colours. One finger moves it and two zoom; a double tap zooms in and
back out. Its size is shown underneath, in the drawing's unit where the file gives one. 3D
solids and pictures linked from outside the file are not drawn, and a DXF saved in binary form
does not open yet.

A `.zip` opens as a list laid out like a folder, and each file in it opens in the viewer it
would get on its own, read straight out of the archive: nothing is unzipped or written to the
phone. Password-protected entries open with their password, and names written by Windows zip
tools in other languages are read as names rather than question marks, with **File name
encoding** in the menu to correct a wrong guess.

Anything else, including files with no extension at all, opens as text when its first bytes
read as text, and says so under the file's name. One that does not read as text offers **View
as text**, which shows the raw contents without renaming the file. Large files load 5 MB at a
time with a **Show more** button, so they open instantly and can still be read end to end.

Word 97-2003 `.doc`, OpenDocument `.odt` and Rich Text `.rtf` are read by code written for
Gander rather than by a bundled library: text and formatting, headings, lists, tables,
pictures, footnotes, headers and footers, in any script. The file's first bytes choose the
reader, so a `.doc` that is Rich Text inside, as many are, opens all the same, and one that
Word saved as a single XML file opens as a Word document. Word 6 and
Word 95 files show their text without formatting.

In a `.pptx`, a chart, diagram, picture, table or text that PPTXjs cannot draw, such as a
radar chart or a TIFF picture, is left out, and a box in its place says
what is missing. The rest of the slide is drawn. EMF and WMF pictures, in decks, Word
files, `.doc`, `.odt` and `.rtf` files and sheets alike, are drawn by emf-converter on Android
System WebView 80 or newer, and get a box saying they cannot be shown on older ones.

PowerPoint 97-2003 `.ppt`, `.pps` and `.pot` open as an outline, read by code written for
Gander too: each slide's title, text, pictures and speaker notes in order, without the slide's
layout. A note at the top says so and offers the file to another app that draws the slides.
Binary `.xls` works.

## Install

Runs on **Android 8.0 (API 26) and up**.

Some formats need a recent Android System WebView, the browser engine built into the
phone: Word documents 80, Markdown files 93 and PDFs 125 (May 2024). Any phone still
receiving WebView updates is well past all three; if yours is not, Gander says so when
you open the file rather than failing quietly.

Below 125, on Android 9 and later, PDFs can open in a simple view: pictures of the
pages, drawn by Android's own PDF renderer in an isolated process, without search, text
selection or form entries, and before Android 15 without highlights or comments. Where
the WebView can't be updated, as on Huawei phones without Google services, PDFs open
there directly; elsewhere the card asking for an update offers it. A PDF inside a zip,
or handed over by another app as a stream, keeps the card.

**From Google Play**, which keeps it updated:
[Gander on Google Play](https://play.google.com/store/apps/details?id=com.arjun.gander&listing=github).
Already installed it from here? Open the listing and tap Update. Play moves your
install over, recents and folder grants included, since both copies are signed with
the same key.

**From GitHub**, for phones without Google Play, or if you'd rather not use it:

1. Download the latest APK from [Releases](../../releases/latest):
   `Gander-x.y.apk` runs on every architecture, since the app ships no native libraries.
2. Copy it to your phone, tap it, and allow "install unknown apps" when asked.
3. Optional: Play Protect may warn about an unknown developer; that is what
   sideloaded open source looks like. Tap "Install anyway".

Updating: install the new APK over the old one; recents and folder grants survive.

**Automatic updates without a store**: with
[Obtainium](https://github.com/ImranR98/Obtainium) installed,
[add Gander in one tap](https://apps.obtainium.imranr.dev/redirect?r=obtainium://app/%7B%22id%22%3A%22com.arjun.gander%22%2C%22url%22%3A%22https%3A%2F%2Fgithub.com%2Fmokshablr%2Fgander%22%2C%22author%22%3A%22mokshablr%22%2C%22name%22%3A%22Gander%22%7D),
or add `https://github.com/mokshablr/gander` as an app source yourself. It follows the
tagged GitHub releases here and updates Gander like a store would.

**Verify before installing**: every release is signed with the same key, so you can
confirm an APK really came from this repo. Obtainium can pin the fingerprint below,
and for a file you have already downloaded:

```sh
apksigner verify --print-certs Gander-x.y.apk
```

Signing certificate SHA-256:

```
5B:5C:F6:4A:94:23:7C:D5:F0:E0:85:76:00:38:BC:1C:EB:DF:18:DA:BA:5C:B3:EA:CA:7C:15:9F:22:A7:E2:4B
```

## How the zero-permission trick works

Gander receives files through the Storage Access Framework and "Open with" intents,
so the OS hands it exactly the documents you chose and nothing else. Office formats
render inside a locked-down WebView whose every request Gander answers itself:
bundled JS libraries load from app assets, the document streams from the content
URI, and anything else gets an empty 404. No network stack is ever touched, and the app does
not declare the INTERNET permission, so there is nothing to audit or trust.

Folder browsing uses `ACTION_OPEN_DOCUMENT_TREE` grants. Note that from Android 11,
Android itself refuses to grant the Downloads root to any app; grant Documents, DCIM or a
subfolder of Downloads instead.

## Build from source

To build it yourself you need JDK 21+ and the Android SDK (platform 36). These are
build requirements only. The installed app runs on Android 8.0 (API 26) and up.

```sh
./gradlew assembleDebug        # installable debug build
./gradlew assembleRelease      # unsigned without a keystore
```

Release signing expects a local, untracked keystore at `keystore/gander.jks`,
alias `gander`. Generate your own with:

```sh
keytool -genkeypair -keystore keystore/gander.jks -alias gander \
  -keyalg RSA -keysize 2048 -validity 10000 \
  -storepass gander-local -keypass gander-local -dname "CN=Gander"
```

That builds and signs with no further setup, because `gander-local` is the
fallback password in `app/build.gradle.kts`. To use a different one, set it in
`~/.gradle/gradle.properties` rather than in the build file:

```properties
GANDER_STORE_PASSWORD=…
GANDER_KEY_PASSWORD=…
```

The keystore is gitignored on purpose: it is a personal signing key and must
never land in a public repo. Neither should its password, which is why the real
one lives outside the tree. Builds signed with your own key will not update an
install of a release from here; the official signing certificate is above.

## Architecture in one paragraph

`ViewerActivity` routes by file extension first, MIME type second (`FileKind.kt`),
into one of four surfaces: a tiled `SubsamplingScaleImageView` for photos, Media3
ExoPlayer for video and audio, a sandboxed WebView for everything rendered by
vendored JS libraries (`app/src/main/assets/viewer/`), PDF included, or a list
(`ArchiveBrowser.kt`) for a `.zip`, whose entries `ArchiveProvider` serves back to
those same surfaces without ever touching the disk. Documents
are handed to the WebView whole. Where pdf.js can't run (`pdfRoute` in
`WebViewFloor.kt`), a PDF's pages are drawn by the platform's `PdfRenderer` in an isolated
process (`PdfRenderService`) and shown as pictures in that same WebView (`SimplePdf.kt`). The
home screen (`MainActivity`) lists recents
(persisted SAF grants) and granted folders (DocumentsContract child queries), with
thumbnails generated off-thread and cached (`Thumbs.kt`), a PDF's by an isolated renderer of
their own (`PdfThumbs.kt`).

[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) has the rest: what the viewer accepts from other
apps, how a document reaches the WebView, the channel between Kotlin and the pages, and what
guards each constraint.

Vendored viewer libraries and their licenses: pdf.js (Apache-2.0), JSZip (MIT),
docx-preview (Apache-2.0), SheetJS CE (Apache-2.0), PPTXjs (MIT),
Apache POI's preset shapes (Apache-2.0),
jQuery 1.11 (MIT), D3 3.x + NVD3 (BSD/Apache), marked (MIT), DOMPurify
(Apache-2.0/MPL), KaTeX (MIT, its fonts OFL-1.1). The app ships no native libraries.

## Roadmap

- F-Droid listing
- iPhone and iPad, if enough people [sponsor it](https://github.com/sponsors/mokshablr)

## Contributing

Issues and small PRs are welcome, see [CONTRIBUTING.md](CONTRIBUTING.md).
If Gander is useful to you, a star helps other people find it. There is a
[sponsor page](https://github.com/sponsors/mokshablr) as well, though a good bug
report is worth more.

## License

[MIT](LICENSE), Copyright (c) 2026 [Arjun Maniyani](https://arjun.maniyani.com/).
Vendored viewer libraries keep their own licenses, listed above; all are
permissive (MIT, Apache, BSD, MPL, and OFL-1.1 for the KaTeX fonts). The full text of every one of them ships inside
the app, in `app/src/main/assets/licences.md`, reachable from About.
