package com.arjun.gander

import java.io.InputStream
import java.nio.ByteBuffer
import java.nio.ByteOrder

/** How much of a file is read to tell whether it is text, which is what git reads to tell. */
private const val TEXT_HEAD_BYTES = 8000

private const val ZERO: Byte = 0
private const val MARK_FF = 0xFF.toByte()
private const val MARK_FE = 0xFE.toByte()

/** Space, tab, line feed and carriage return: the blank space prose.js steps over. */
private val BLANKS = setOf(0x20, 0x09, 0x0A, 0x0D)

/**
 * Where a file goes that neither its name nor its type places, from its first bytes and its
 * [length], which is 0 or less when nobody can say.
 *
 * WhatsApp can hand a drawing or a model over with no .dxf or .stl on its name, and both can be
 * text, so they are looked for first (discussion #104). Anything else that reads as text opens
 * as text (issue #51).
 */
internal fun unknownFileOpensAs(stream: InputStream, length: Long): FileKind {
    val head = head(stream)
    return when {
        isBinaryStl(head, length) || startsAsTextStl(head) -> FileKind.MODEL
        startsAsDxf(head) -> FileKind.DRAWING
        isText(head) -> FileKind.TEXT
        else -> FileKind.UNSUPPORTED
    }
}

/**
 * Whether a file starts as a DXF does: pairs of lines, a code and its value, the first of them
 * opening a section once any comments, code 999, are past. A binary DXF counts too, since the
 * drawing page says what to do with one.
 */
private fun startsAsDxf(head: ByteArray): Boolean {
    val text = letters(head)
    if (text.startsWith("AutoCAD Binary DXF")) return true
    // Split as drawing-dxf.js splits it, or a file sent there could get its error instead
    val pairs = text.splitToSequence('\n').map { it.trim() }.chunked(2).dropWhile { it[0] == "999" }
    val (section, name) = pairs.take(2).toList().takeIf { it.size == 2 } ?: return false
    return section == listOf("0", "SECTION") && name[0] == "2"
}

/** A binary STL's header, its triangle count included, and what each triangle takes. */
private const val STL_HEADER_BYTES = 84
private const val STL_TRIANGLE_BYTES = 50L

/**
 * Whether a file is exactly as long as a binary STL with its count of triangles. Nothing else in
 * one tells it apart: its header is free text.
 */
private fun isBinaryStl(head: ByteArray, length: Long): Boolean {
    if (head.size < STL_HEADER_BYTES) return false
    val count = ByteBuffer.wrap(head).order(ByteOrder.LITTLE_ENDIAN).getInt(STL_HEADER_BYTES - 4).toUInt().toLong()
    return count > 0 && length == STL_HEADER_BYTES + STL_TRIANGLE_BYTES * count
}

/** A text STL's name line and its first facet, since plain writing can begin with "solid" too. */
private val TEXT_STL_START = Regex("""^\s*solid\b[^\r\n]*[\r\n]\s*facet\s+normal\b""", RegexOption.IGNORE_CASE)

private fun startsAsTextStl(head: ByteArray): Boolean = isText(head) && TEXT_STL_START.containsMatchIn(letters(head))

/** The first bytes as letters, past a UTF-8 byte order mark. */
private fun letters(head: ByteArray): String =
    String(head, Charsets.ISO_8859_1).removePrefix("\u00EF\u00BB\u00BF")

/**
 * Whether a .dot opens as text rather than in the prose page. Issue #58.
 *
 * Word 97-2003 saves its templates as .dot and Graphviz saves its graphs as .dot, and the prose
 * page reads only the templates. A Word file has zero bytes in its first few, so a .dot that
 * reads as text is not one. Rich Text and an OpenDocument saved as one XML file are text too,
 * and the prose page reads those, so they stay with it.
 */
internal fun dotOpensAsText(stream: InputStream): Boolean = dotReadsAsText(head(stream))

private fun dotReadsAsText(head: ByteArray): Boolean = isText(head) && !startsAsProseText(head)

/**
 * Which page a file bound for the prose page opens in, from its first bytes.
 *
 * Word can also save a document as one XML file holding every part of a .docx, and some systems
 * hand those out named .doc. The prose page would take it for a flat OpenDocument and fail, so
 * it goes to the Word page, which zips it back up. A .dot that reads as text is a Graphviz graph,
 * as [dotOpensAsText] says, and a .pot that does is a translation template, gettext's. A .ppt
 * that is a zip is a .pptx under the old name, which the prose page would take for an
 * OpenDocument and fail on, so it goes to the slides. Everything else is a Word or PowerPoint
 * 97-2003 file for the prose page.
 */
internal fun wordFileOpensAs(stream: InputStream, ext: String): FileKind {
    val head = head(stream)
    return when {
        startsAsWordXmlPackage(head) -> FileKind.DOCX
        FileKind.isLegacyDeck(ext, null) && startsAsZip(head) -> FileKind.PPTX
        (ext == "dot" || ext == "pot") && dotReadsAsText(head) -> FileKind.TEXT
        else -> FileKind.PROSE
    }
}

private fun startsAsZip(head: ByteArray): Boolean =
    head.size >= 4 && head[0] == 'P'.code.toByte() && head[1] == 'K'.code.toByte() &&
        head[2] == 3.toByte() && head[3] == 4.toByte()

/** The namespace a single-file Office package's root is in, which nothing else uses. */
private const val XML_PACKAGE_NS = "http://schemas.microsoft.com/office/2006/xmlPackage"

private fun startsAsWordXmlPackage(head: ByteArray): Boolean =
    startsAsProseText(head) && String(head, Charsets.UTF_8).contains(XML_PACKAGE_NS)

private fun head(stream: InputStream): ByteArray {
    val head = ByteArray(TEXT_HEAD_BYTES)
    var filled = 0
    while (filled < head.size) {
        val n = stream.read(head, filled, head.size - filled)
        if (n < 0) break
        filled += n
    }
    return head.copyOf(filled)
}

/**
 * Text has no zero byte in it and nearly everything else has one early, which is how git and
 * most editors tell the two apart. UTF-16 is half zeros and still text, so a file that opens
 * with its byte order mark counts, since the text page reads those.
 */
private fun isText(head: ByteArray): Boolean {
    val utf16 = head.size >= 2 &&
        ((head[0] == MARK_FF && head[1] == MARK_FE) || (head[0] == MARK_FE && head[1] == MARK_FF))
    return utf16 || head.none { it == ZERO }
}

/**
 * Whether a file starts as Rich Text or a flat OpenDocument does, looked at as vwProseSniff in
 * prose.js looks: past a UTF-8 byte order mark and up to 64 bytes of blank space. The two must
 * agree, or a file this sends to the prose page would get its error instead.
 */
private fun startsAsProseText(head: ByteArray): Boolean {
    val utf8Mark = head.size >= 3 &&
        head[0] == 0xEF.toByte() && head[1] == 0xBB.toByte() && head[2] == 0xBF.toByte()
    var at = if (utf8Mark) 3 else 0
    while (at < 64 && at < head.size && head[at].toInt() in BLANKS) at++
    fun startsWith(text: String) =
        at + text.length <= head.size && text.indices.all { head[at + it] == text[it].code.toByte() }
    return startsWith("{\\rtf") || startsWith("<?xml") || startsWith("<office:document")
}
