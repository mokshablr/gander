package com.arjun.gander

/**
 * What we know how to display, and which bundled HTML page renders it
 * (empty page means a native view handles it).
 */
enum class FileKind(val page: String) {
    IMAGE(""),
    IMAGE_WEB("imgweb.html"),
    PDF("pdf.html"),

    /**
     * A PDF on a phone whose WebView pdf.js can't run on, drawn a whole page at a time by
     * Android's own PdfRenderer in an isolated process. [detect] never says it: which view a PDF
     * gets takes the phone and the file to decide, not the file's name. See [pdfRoute].
     */
    PDF_SIMPLE("pdfsimple.html"),
    PLAYER(""),
    DOCX("docx.html"),

    /**
     * OpenDocument text, Rich Text and Word 97-2003, read by Gander's own readers in one
     * page, which asks the file's first bytes which it is: a ".doc" is Rich Text about as
     * often as not. Issues #4 and #13. PowerPoint 97-2003
     * too, drawn there as an outline of its slides' text and pictures, since Word and
     * PowerPoint files of those years begin with the same bytes and only their insides differ.
     */
    PROSE("prose.html"),
    XLSX("xlsx.html"),
    PPTX("pptx.html"),
    MD("md.html"),

    /**
     * A web page saved as a file, drawn without its scripts and with nothing fetched from off the
     * phone. Issue #93.
     */
    HTML("html.html"),
    TEXT("text.html"),

    /** A 3D model, drawn with WebGL by a page of Gander's own. STL for now. */
    MODEL("model.html"),

    /** A 2D CAD drawing, a DXF, drawn on a canvas by a page of Gander's own. */
    DRAWING("drawing.html"),

    /**
     * A book: a zip of web pages, read a chapter at a time by a page of Gander's own over
     * the zip and sanitising libraries the app already carried. Issue #50.
     */
    EPUB("epub.html"),

    /** A .zip, which is listed rather than drawn: see ArchiveBrowser. Issue #30. */
    ARCHIVE(""),
    UNSUPPORTED("unsupported.html");

    /**
     * Counted in pages: its page says which one is on screen. A PDF, in either view, and a Word
     * document, since issue #47, also go to one when asked. A book has no pages of its own and
     * counts equal stretches of its files instead, which the viewer shows as how far through it
     * the reader is.
     */
    val paged: Boolean get() = this == PDF || this == PDF_SIMPLE || this == DOCX || this == EPUB

    /**
     * Reopens where the reader left it, without pages to count: its page says where it is as a
     * book does, in its own measure (spot.js), and is handed that back when it opens again.
     * Issue #92. A PDF and a Word document reopen at their page, and a book at its place, instead.
     */
    val keepsSpot: Boolean get() =
        this == PROSE || this == MD || this == TEXT || this == HTML || this == PPTX || this == XLSX

    /**
     * Turns its pages over for night mode, a PDF in either view: the simple view turns the whole
     * page over, photographs too, since its renderer says nothing of where they are. A Word
     * document, and a .doc, .odt or .rtf, since they are paper as Word's is and one switch should
     * darken all of them. A spreadsheet too (#87): it keeps its own colours until the reader asks,
     * as the others do. Not a book: its page is prose and follows the phone's theme, as a
     * Markdown file's does.
     */
    val turnsOver: Boolean get() =
        this == PDF || this == PDF_SIMPLE || this == DOCX || this == PROSE || this == XLSX

    /**
     * Laid out at the screen's width, so larger letters rewrap rather than run off the side, and
     * offered Text size from the start. A book is too, once its page says the chapter on screen
     * reflows: see [PageReadout.applyTextSize]. Text covers code and subtitles as well.
     */
    val sizesText: Boolean get() = this == TEXT || this == MD || this == HTML

    /**
     * Drawn from text the reader may want to see as it is written: Show as text opens it in the
     * text page instead, and back again.
     */
    val showsAsText: Boolean get() = this == MD || this == HTML

    /**
     * Has its double tap zoomed by [DoubleTapZoom], and its page turns the WebView's own off. A
     * page or a picture is about as wide as the screen, so the WebView's own went in by a fifth
     * to two fifths. Not a sheet, whose page zooms itself, double taps included, so that its
     * column letters and frozen panes stay on screen at any size: see xlsx.js.
     */
    val zoomedOnDoubleTap: Boolean
        get() = this == PDF || this == PDF_SIMPLE || this == DOCX || this == PROSE || this == PPTX ||
            this == IMAGE_WEB

    companion object {
        private val imageExt = setOf("jpg", "jpeg", "png", "webp", "bmp", "heic", "heif")
        private val imageWebExt = setOf("gif", "svg", "avif", "ico")

        // Each Office format's relatives are its own package with the main part declared as
        // something else: a template, a slide show, or a file allowed macros, which no viewer
        // here runs. The renderers read them as they read the format itself, and
        // tests/viewer opens one of each to prove it.
        private val wordExt = setOf("docx", "docm", "dotx")

        // A PowerPoint 97-2003 deck, slide show and template, which the prose page draws as an outline
        private val deckExt = setOf("ppt", "pps", "pot")
        private val proseExt = setOf("odt", "ott", "fodt", "rtf", "doc", "dot") + deckExt
        private val sheetExt = setOf("xlsx", "xls", "xlsm", "xlsb", "xltx", "csv", "ods")
        private val slideExt = setOf("pptx", "ppsx", "pptm", "potx")
        private val mdExt = setOf("md", "markdown")
        private val mdMimes = setOf("text/markdown", "text/x-markdown")
        private val htmlExt = setOf("html", "htm")
        private val modelExt = setOf("stl")
        private val drawingExt = setOf("dxf")
        private val bookExt = setOf("epub")
        private val archiveExt = setOf("zip")
        private val videoExt = setOf(
            "mp4", "m4v", "mov", "mkv", "webm", "3gp", "3g2", "m2ts", "mts", "avi", "flv"
        )
        private val audioExt = setOf(
            "mp3", "m4a", "aac", "flac", "wav", "ogg", "oga", "opus", "amr"
        )
        private val textExt = setOf(
            "txt", "log", "json", "xml", "yaml", "yml",
            "kt", "java", "py", "js", "ts", "css", "sh", "zsh", "bash",
            "c", "cpp", "h", "hpp", "rs", "go", "rb", "php", "sql", "swift", "dart",
            "gradle", "properties", "toml", "ini", "cfg", "conf", "tex", "r",
            // Subtitles, a playlist and the notes that come with a download, all text under
            // another name. The playlist is text even when it is labelled audio: see
            // playlistMimes.
            "srt", "vtt", "m3u", "nfo",
            // Hardware description: Verilog and SystemVerilog sources and headers, and VHDL.
            // A .vhd is also a virtual disk's name, which is not a file opened on a phone.
            "v", "vh", "sv", "svh", "vhd", "vhdl",
            // A Graphviz graph, shown as the text it is written in. Its other name, .dot, is a
            // Word template's too, so the viewer asks a .dot's first bytes: see dotReadsAsText.
            // Issue #58.
            "gv"
        )

        private const val MIME_DOCX =
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        private const val MIME_XLSX =
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        private const val MIME_PPTX =
            "application/vnd.openxmlformats-officedocument.presentationml.presentation"
        private const val MIME_ODS = "application/vnd.oasis.opendocument.spreadsheet"
        private const val MIME_ODT = "application/vnd.oasis.opendocument.text"
        private const val MIME_OTT = "application/vnd.oasis.opendocument.text-template"
        private const val MIME_DOC = "application/msword"
        private const val MIME_PPT = "application/vnd.ms-powerpoint"
        private val proseMimes = setOf(MIME_ODT, MIME_OTT, MIME_DOC, MIME_PPT, "application/rtf", "text/rtf")
        private const val MIME_ZIP = "application/zip"
        private const val MIME_EPUB = "application/epub+zip"

        /** What Windows calls a zip, and so what one attached on Windows often arrives as. */
        private const val MIME_ZIP_WINDOWS = "application/x-zip-compressed"

        // The Office relatives by type, written in lower case because that is how route()
        // compares: see detect().
        private val wordMimes = setOf(
            MIME_DOCX,
            "application/vnd.ms-word.document.macroenabled.12",
            "application/vnd.openxmlformats-officedocument.wordprocessingml.template",
        )
        private val sheetMimes = setOf(
            MIME_XLSX,
            "application/vnd.openxmlformats-officedocument.spreadsheetml.template",
            "application/vnd.ms-excel",
            "application/vnd.ms-excel.sheet.macroenabled.12",
            "application/vnd.ms-excel.sheet.binary.macroenabled.12",
            "text/csv",
            MIME_ODS,
        )
        private val slideMimes = setOf(
            MIME_PPTX,
            "application/vnd.openxmlformats-officedocument.presentationml.slideshow",
            "application/vnd.ms-powerpoint.presentation.macroenabled.12",
            "application/vnd.openxmlformats-officedocument.presentationml.template",
        )

        /**
         * An STL, under every name it goes by. model/stl is the registered one, the two x.
         * ones and application/sla are what Linux desktops and older servers say, and
         * application/vnd.ms-pki.stl is what Android itself gives a .stl, having taken the
         * extension for a Windows certificate trust list. That last is the type a file
         * manager sends, so without it Gander would never be offered one.
         */
        private val modelMimes = setOf(
            "model/stl",
            "model/x.stl-binary",
            "model/x.stl-ascii",
            "application/sla",
            "application/vnd.ms-pki.stl",
        )

        /**
         * A DXF, under the types it is sent as. image/vnd.dxf is the registered one, which is
         * also why a DXF must be caught before anything image/ goes to the picture viewer; the
         * application/ ones are what some servers and older desktops say. Android itself names
         * no type for a .dxf, so a file manager sends one as application/octet-stream, and it
         * goes by its name: see the manifest.
         */
        private val drawingMimes = setOf(
            "image/vnd.dxf",
            "image/x-dxf",
            "application/dxf",
            "application/x-dxf",
        )

        /**
         * Text whose type is not text/. SubRip's is the one Android 10 and later give a .srt,
         * and the last three are what they give a .js, a .rb and a .sql.
         */
        private val textMimes = setOf(
            "application/json", "application/xml", "application/x-subrip",
            "application/javascript", "application/x-ruby", "application/x-sql",
        )

        /**
         * An .m3u playlist, which Android labels as audio. It is a list of where its tracks
         * are, as paths beside it or as links, and the player can follow neither: Gander
         * holds a grant for the playlist alone and has no network. So one that arrives with
         * no extension opens as text too, which at least lists what was on it.
         */
        private val playlistMimes = setOf("audio/x-mpegurl", "audio/mpegurl")

        /**
         * Whether a file the player opens is a track rather than a video: by its extension, and
         * failing that by the type its provider gave. A video's extension wins over an audio type,
         * so a clip.mp4 sent as audio still has its picture.
         */
        fun isAudio(ext: String, mime: String?): Boolean =
            ext in audioExt || (ext !in videoExt && mime?.lowercase()?.startsWith("audio/") == true)

        /**
         * Whether a file bound for the prose page is a PowerPoint 97-2003 one, by its name, or
         * by its type when its name is not a prose format's. The file list badges it as slides.
         */
        fun isLegacyDeck(ext: String, mime: String?): Boolean =
            ext in deckExt || (ext !in proseExt && mime?.lowercase() == MIME_PPT)

        /**
         * Where a file goes: by its extension, and failing that by the type its provider gave.
         *
         * The type is lowercased first. MIME types are case-insensitive, and the spellings
         * that reach Gander differ: Android 10 and later report every type in lower case,
         * while the registered one for a .docm, a .pptm, a .xlsm or a .xlsb says macroEnabled,
         * and an app that passes on the type a file was sent with can hand over either. That
         * is also why the manifest, whose matching is case-sensitive, claims those in both
         * spellings.
         */
        fun detect(ext: String, mime: String?): FileKind = route(ext, mime?.lowercase())

        private fun route(ext: String, mime: String?): FileKind = when {
            // .ts is TypeScript unless the provider says it is a video container
            ext == "ts" && mime?.startsWith("video/") == true -> PLAYER
            ext in imageExt -> IMAGE
            ext in imageWebExt -> IMAGE_WEB
            ext == "pdf" -> PDF
            ext in videoExt || ext in audioExt -> PLAYER
            ext in wordExt -> DOCX
            ext in proseExt -> PROSE
            ext in sheetExt -> XLSX
            ext in slideExt -> PPTX
            ext in mdExt -> MD
            ext in htmlExt -> HTML
            ext in textExt -> TEXT
            ext in modelExt -> MODEL
            ext in drawingExt -> DRAWING
            ext in bookExt -> EPUB
            ext in archiveExt -> ARCHIVE
            mime == "application/pdf" -> PDF
            // Ahead of the audio branch, which would otherwise take it
            mime in playlistMimes -> TEXT
            mime?.startsWith("video/") == true || mime?.startsWith("audio/") == true -> PLAYER
            mime in wordMimes -> DOCX
            mime in proseMimes -> PROSE
            mime in sheetMimes -> XLSX
            mime in slideMimes -> PPTX
            mime in modelMimes -> MODEL
            // Ahead of the picture branch, since a DXF's registered type is an image's
            mime in drawingMimes -> DRAWING
            mime == MIME_EPUB -> EPUB
            mime == MIME_ZIP || mime == MIME_ZIP_WINDOWS -> ARCHIVE
            mime?.startsWith("image/") == true -> IMAGE_WEB
            // Both ahead of the text branch, which would otherwise take them
            mime == "text/html" -> HTML
            mime in mdMimes -> MD
            mime?.startsWith("text/") == true -> TEXT
            mime in textMimes -> TEXT
            else -> UNSUPPORTED
        }
    }
}
