package com.arjun.gander

import com.google.common.truth.Truth.assertThat
import com.google.common.truth.Truth.assertWithMessage
import java.io.ByteArrayInputStream
import java.io.InputStream
import org.junit.Test

/** Where a file goes by its first bytes, when its name and type don't settle it. Issue #51. */
class ReadsAsTextTest {

    private fun unknown(bytes: ByteArray, length: Long = bytes.size.toLong()): FileKind =
        unknownFileOpensAs(ByteArrayInputStream(bytes), length)

    private fun reads(bytes: ByteArray): Boolean = unknown(bytes) == FileKind.TEXT

    @Test
    fun plainLettersAreText() {
        assertThat(reads("key = value\n# a comment\n".toByteArray())).isTrue()
    }

    /** No encoding of text a phone meets without a mark has a zero byte in it. */
    @Test
    fun lettersBeyondEnglishAreTextInUtf8AndInTheOldSingleByteEncodings() {
        assertThat(reads("Żółć, café, 日本語\n".toByteArray(Charsets.UTF_8))).isTrue()
        assertThat(reads("café au lait\n".toByteArray(Charsets.ISO_8859_1))).isTrue()
    }

    @Test
    fun aZeroByteIsNotText() {
        assertThat(reads(byteArrayOf('P'.code.toByte(), 'K'.code.toByte(), 3, 4, 0, 0))).isFalse()
        assertThat(reads("words, then".toByteArray() + byteArrayOf(0) + "more words".toByteArray())).isFalse()
    }

    /** Half of UTF-16 is zeros, and the text page reads it where the file says which way round it is. */
    @Test
    fun utf16WithItsMarkIsText() {
        val words = "Ferry at nine\n"
        assertThat(reads(byteArrayOf(0xFF.toByte(), 0xFE.toByte()) + words.toByteArray(Charsets.UTF_16LE))).isTrue()
        assertThat(reads(byteArrayOf(0xFE.toByte(), 0xFF.toByte()) + words.toByteArray(Charsets.UTF_16BE))).isTrue()
    }

    /** Without the mark the text page would read it as noise, so the card is the honest answer. */
    @Test
    fun utf16WithoutItsMarkIsNot() {
        assertThat(reads("Ferry at nine\n".toByteArray(Charsets.UTF_16LE))).isFalse()
    }

    @Test
    fun anEmptyFileIsText() {
        assertThat(reads(ByteArray(0))).isTrue()
    }

    /** Only the start is read: a zero far into a long file does not send its reader to the card. */
    @Test
    fun aZeroPastTheStartIsNotLookedFor() {
        val long = ByteArray(20_000) { 'a'.code.toByte() }
        long[7_999] = 0
        assertThat(reads(long)).isFalse()
        long[7_999] = 'a'.code.toByte()
        long[8_000] = 0
        assertThat(reads(long)).isTrue()
    }

    /** A provider may hand over a few bytes at each read, and the start is still read through. */
    @Test
    fun aStreamThatComesInSmallPiecesIsReadAsFar() {
        val bytes = ByteArray(6_000) { 'a'.code.toByte() }
        bytes[5_000] = 0
        val trickle = object : InputStream() {
            private val all = ByteArrayInputStream(bytes)
            override fun read(): Int = all.read()
            override fun read(b: ByteArray, off: Int, len: Int): Int = all.read(b, off, minOf(len, 7))
        }
        assertThat(unknownFileOpensAs(trickle, bytes.size.toLong())).isEqualTo(FileKind.UNSUPPORTED)
    }

    /** A DXF is text too, so it has to be known for a drawing first. Discussion #104. */
    @Test
    fun aDxfIsADrawing() {
        val start = "  0\nSECTION\n  2\nHEADER\n  9\n\$ACADVER\n  1\nAC1032\n"
        val drawings = mapOf(
            "as ezdxf writes it" to start,
            "with Windows line endings" to start.replace("\n", "\r\n"),
            "with comments first" to "999\nmade by a laser cutter\n999\nSECTION\n$start",
            "with no header" to "0\nSECTION\n2\nENTITIES\n0\nENDSEC\n0\nEOF\n",
            "after a byte order mark" to "\uFEFF$start",
            "binary, which the drawing page has a card for" to "AutoCAD Binary DXF\r\n\u001A\u0000",
        )
        for ((how, text) in drawings) {
            assertWithMessage(how).that(unknown(text.toByteArray())).isEqualTo(FileKind.DRAWING)
        }
    }

    @Test
    fun textThatOnlyLooksLikeTheStartOfADxfIsText() {
        val texts = listOf(
            "0\n", "0\nSECTION\n", "0\nSECTION\n3\nHEADER\n", "0\nTABLE\n2\nLAYER\n",
            "SECTION\n2\nHEADER\n", "999\nonly a comment\n", "1\n2\n3\n4\n",
        )
        for (text in texts) {
            assertWithMessage(text).that(unknown(text.toByteArray())).isEqualTo(FileKind.TEXT)
        }
    }

    /** Both kinds, and a binary one whose header begins as a text one does, as SolidWorks writes it. */
    @Test
    fun anStlIsAModel() {
        val binary = Fixtures.bytes("bracket.stl")
        val text = Fixtures.bytes("bracket-ascii.stl")
        val solid = "solid bracket".toByteArray()
        assertThat(unknown(binary)).isEqualTo(FileKind.MODEL)
        assertThat(unknown(solid + binary.drop(solid.size))).isEqualTo(FileKind.MODEL)
        assertThat(unknown(text)).isEqualTo(FileKind.MODEL)
        val windows = String(text).replace("\n", "\r\n").uppercase()
        assertThat(unknown(windows.toByteArray())).isEqualTo(FileKind.MODEL)
        assertThat(unknown("\uFEFF${String(text)}".toByteArray())).isEqualTo(FileKind.MODEL)
        // With no name for the solid
        assertThat(unknown("solid\nfacet normal 0 0 1\n".toByteArray())).isEqualTo(FileKind.MODEL)
    }

    /** A binary STL is known by its length alone, so one cut short, or of no known length, is not. */
    @Test
    fun aFileOfAnotherLengthIsNotABinaryStl() {
        val binary = Fixtures.bytes("bracket.stl")
        assertThat(unknown(binary.copyOf(binary.size - 1))).isEqualTo(FileKind.UNSUPPORTED)
        assertThat(unknown(binary, length = -1)).isEqualTo(FileKind.UNSUPPORTED)
        assertThat(unknown(ByteArray(84))).isEqualTo(FileKind.UNSUPPORTED)
        assertThat(unknown(binary.copyOf(83))).isEqualTo(FileKind.UNSUPPORTED)
    }

    @Test
    fun wordsThatBeginWithSolidAreText() {
        val texts = listOf(
            "solid advice\nfor every day\n", "solid\n", "solidarity\nfacet normal\n",
            "a solid bracket\nfacet normal 0 0 1\n", "solid facet normal\n",
        )
        for (words in texts) {
            assertWithMessage(words).that(unknown(words.toByteArray())).isEqualTo(FileKind.TEXT)
        }
    }

    private fun dotIsText(bytes: ByteArray): Boolean = dotOpensAsText(ByteArrayInputStream(bytes))

    /** Graphviz saves its graphs as .dot, and a graph is text, comment first or not. Issue #58. */
    @Test
    fun aGraphvizDotOpensAsText() {
        assertThat(dotIsText("digraph G {\n  a -> b;\n}\n".toByteArray())).isTrue()
        assertThat(dotIsText("/* made by a build tool */\nstrict graph {\n  a -- b\n}\n".toByteArray())).isTrue()
    }

    /** A Word 97-2003 template is a Word file, which the prose page reads. */
    @Test
    fun aWordTemplateDotDoesNot() {
        assertThat(dotIsText(Fixtures.bytes("legacy.doc"))).isFalse()
    }

    /**
     * Rich Text and an OpenDocument saved as one XML file are text the prose page reads, under a
     * .dot as under any name, past a byte order mark and blank lines as prose.js steps over them.
     */
    @Test
    fun richTextAndFlatOpenDocumentDotsStayWithTheProsePage() {
        val mark = byteArrayOf(0xEF.toByte(), 0xBB.toByte(), 0xBF.toByte())
        assertThat(dotIsText(Fixtures.bytes("memo.rtf"))).isFalse()
        assertThat(dotIsText(mark + "\r\n\t {\\rtf1\\ansi Dear Sam}".toByteArray())).isFalse()
        assertThat(dotIsText("<?xml version=\"1.0\"?>\n<office:document/>".toByteArray())).isFalse()
        assertThat(dotIsText("<office:document office:version=\"1.3\"/>".toByteArray())).isFalse()
    }

    private fun opensAs(bytes: ByteArray, ext: String): FileKind =
        wordFileOpensAs(ByteArrayInputStream(bytes), ext)

    /**
     * Word's single-file XML under a .doc or .dot name goes to the Word page, which zips it back
     * up, since the prose page would take it for a flat OpenDocument and fail.
     */
    @Test
    fun aWordXmlPackageOpensInTheWordPage() {
        val pkg = Fixtures.bytes("word-package.doc")
        assertThat(opensAs(pkg, "doc")).isEqualTo(FileKind.DOCX)
        assertThat(opensAs(pkg, "dot")).isEqualTo(FileKind.DOCX)
    }

    /** Everything else keeps the page it had: Word 97 and flat OpenDocument the prose page, a graph text. */
    @Test
    fun otherDocAndDotFilesKeepTheirPages() {
        assertThat(opensAs(Fixtures.bytes("legacy.doc"), "doc")).isEqualTo(FileKind.PROSE)
        assertThat(opensAs(Fixtures.bytes("legacy.doc"), "dot")).isEqualTo(FileKind.PROSE)
        assertThat(opensAs(Fixtures.bytes("memo.rtf"), "doc")).isEqualTo(FileKind.PROSE)
        assertThat(opensAs("<?xml version=\"1.0\"?>\n<office:document/>".toByteArray(), "doc"))
            .isEqualTo(FileKind.PROSE)
        assertThat(opensAs("digraph G {\n  a -> b;\n}\n".toByteArray(), "dot")).isEqualTo(FileKind.TEXT)
        assertThat(opensAs("digraph G {\n  a -> b;\n}\n".toByteArray(), "doc")).isEqualTo(FileKind.PROSE)
    }

    /** A .pot is a PowerPoint template, or the text a program's translators start from. */
    @Test
    fun aTranslationTemplatePotOpensAsText() {
        val strings = "msgid \"\"\nmsgstr \"\"\n\nmsgid \"Open\"\nmsgstr \"\"\n"
        assertThat(opensAs(strings.toByteArray(), "pot")).isEqualTo(FileKind.TEXT)
        assertThat(opensAs(Fixtures.bytes("outline.ppt"), "pot")).isEqualTo(FileKind.PROSE)
    }
}
