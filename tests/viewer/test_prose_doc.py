"""prose.html's Word 97-2003 reader, on files written for one test each.

legacy.doc, which test_prose.py reads beside the other two formats, is one short
document, and each bug pinned here needs a file of another shape. Word97 below writes
them at test time, by hand from MS-DOC and MS-CFB the way make_fixtures.py writes
legacy.doc, so that none has to be committed. Their words are invented, as every
fixture's are.
"""

import re
import struct
import time

import pytest

from server import FIXTURES


def u16(v): return struct.pack("<H", v)
def i16(v): return struct.pack("<h", v)
def u32(v): return struct.pack("<I", v)
def i32(v): return struct.pack("<i", v)


def sprm(code, operand=b"\x01"):
    """A sprm: a two-byte code, which says how long its operand is, then the operand."""
    return u16(code) + operand


# The sprms these files use, by their names in MS-DOC
BOLD = sprm(0x0835)             # sprmCFBold
SPECIAL = sprm(0x0855)          # sprmCFSpec: the character is an anchor, a picture or a note mark
IN_TABLE = sprm(0x2416)         # sprmPFInTable
ROW_END = sprm(0x2417)          # sprmPFTtp: the mark that ends a table row

# ---------------------------------------------------------------------------
# The compound file
# ---------------------------------------------------------------------------

END, FREE, FATSECT, NOSTREAM = 0xFFFFFFFE, 0xFFFFFFFF, 0xFFFFFFFD, 0xFFFFFFFF


def cfb_header(shift, fat_count, first_dir, fat_sectors, first_difat=END, difat_count=0):
    h = bytearray(512)
    h[0:8] = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"
    h[0x18:0x1A] = u16(0x3E)                         # minor version
    h[0x1A:0x1C] = u16(3 if shift == 9 else 4)       # major version, which sets the sector size
    h[0x1C:0x1E] = u16(0xFFFE)                       # byte order
    h[0x1E:0x20] = u16(shift)
    h[0x20:0x22] = u16(6)                            # 64-byte mini sectors
    h[0x2C:0x30] = u32(fat_count)
    h[0x30:0x34] = u32(first_dir)
    h[0x38:0x3C] = u32(4096)                         # streams this short live in the mini stream
    h[0x3C:0x40] = u32(END)                          # there is no mini FAT
    h[0x44:0x48] = u32(first_difat)
    h[0x48:0x4C] = u32(difat_count)
    for i in range(109):
        h[0x4C + 4 * i:0x50 + 4 * i] = u32(fat_sectors[i] if i < len(fat_sectors) else FREE)
    return h


def dir_entry(name, kind, start=END, size=0, child=NOSTREAM, right=NOSTREAM):
    e = bytearray(128)
    if kind:
        raw = name.encode("utf-16-le") + b"\0\0"
        e[0:len(raw)] = raw
        e[64:66] = u16(len(raw))
        e[66] = kind
        e[67] = 1                                    # black
    e[68:80] = u32(NOSTREAM) + u32(right) + u32(child)
    e[116:120] = u32(start)
    e[120:124] = u32(size)
    return bytes(e)


def compound(streams, stored=None):
    """
    A compound file around streams, in 512-byte sectors: the FAT, the directory, then
    each stream in a chain of its own. A stream shorter than 4,096 bytes is padded to
    that, so that none belongs in the mini stream, which this does not write. Those in
    stored go in a storage named ObjectPool, where Word keeps what a document embeds.
    """
    stored = stored or {}
    blobs = [(name, data + bytes(max(0, 4096 - len(data)))) for name, data in [*streams.items(), *stored.items()]]
    entries = len(blobs) + (2 if stored else 1)
    counts = [-(-128 * entries // 512)] + [-(-len(data) // 512) for _, data in blobs]
    fat_count = 1
    while 128 * fat_count < fat_count + sum(counts):
        fat_count += 1
    assert fat_count <= 109, "more FAT than the header can list"
    fat = [FATSECT] * fat_count + [FREE] * (127 * fat_count)
    starts, at = [], fat_count
    for count in counts:
        starts.append(at)
        fat[at:at + count] = list(range(at + 1, at + count)) + [END]
        at += count

    directory = dir_entry("Root Entry", 5, child=1)
    for i, (name, data) in enumerate(blobs):
        last = i + 1 in (len(streams), len(blobs))
        after = len(blobs) + 1 if stored and i + 1 == len(streams) else NOSTREAM
        directory += dir_entry(name, 2, starts[i + 1], len(data), right=after if last else i + 2)
    if stored:
        directory += dir_entry("ObjectPool", 1, child=len(streams) + 1)
    directory += dir_entry("", 0) * ((512 * counts[0] - len(directory)) // 128)
    body = b"".join(data + bytes(-len(data) % 512) for _, data in blobs)
    header = cfb_header(9, fat_count, starts[0], list(range(fat_count)))
    return bytes(header) + b"".join(u32(v) for v in fat) + directory + body


# ---------------------------------------------------------------------------
# The document
# ---------------------------------------------------------------------------

# A stylesheet with no styles, and a font table with one font, as legacy.doc has
EMPTY_STSH = u16(18) + u16(0) + u16(10) + u16(0) * 4 + u16(0) * 3
_NAME = "Times New Roman".encode("utf-16-le") + b"\0\0"
_FFN = bytes([40 + len(_NAME) - 1, 0x12]) + u16(400) + bytes(36) + _NAME
ONE_FONT = u16(1) + u16(0) + _FFN


def papx_in_fkp(grpprl):
    """A paragraph's istd and sprms as a formatting page holds them, counted in words."""
    if len(grpprl) % 2:
        return bytes([(len(grpprl) + 1) // 2]) + grpprl
    return bytes([0, len(grpprl) // 2]) + grpprl


def fkp_page(runs, index_size, encode):
    page = bytearray(512)
    n = len(runs)
    for i, (fc, _, _) in enumerate(runs):
        page[4 * i:4 * i + 4] = u32(fc)
    page[4 * n:4 * n + 4] = u32(runs[-1][1])
    top, placed = 511, {}
    for i, (_, _, props) in enumerate(runs):
        if not props:
            continue
        if props not in placed:
            blob = encode(props)
            top = (top - len(blob)) & ~1
            page[top:top + len(blob)] = blob
            placed[props] = top
        page[4 * (n + 1) + index_size * i] = placed[props] // 2
    assert top >= 4 * (n + 1) + index_size * n
    page[511] = n
    return bytes(page)


def fkp(runs, index_size, encode):
    """
    Runs of (fc, fc_end, properties) in 512-byte formatting pages, as many to a page as
    fit: the FCs, an entry of index_size bytes per run whose first byte says where its
    properties are, in words, and the properties packed down from the end, shared by
    the runs that have the same. Answers [(first fc, page)].
    """
    pages, start = [], 0
    while start < len(runs):
        end, used, seen = start, 0, set()
        while end < len(runs):
            props = runs[end][2]
            more = len(encode(props)) + 1 if props and props not in seen else 0
            if 4 * (end - start + 2) + index_size * (end - start + 1) + used + more > 511:
                break
            used += more
            seen.add(props)
            end += 1
        assert end > start, "a run's properties do not fit a page"
        pages.append((runs[start][0], fkp_page(runs[start:end], index_size, encode)))
        start = end
    return pages


def bin_table(pages, first, fc_end):
    """PlcBteChpx or PlcBtePapx: the FC each page starts at, the end, the page numbers."""
    return (b"".join(u32(fc) for fc, _ in pages) + u32(fc_end) +
            b"".join(u32(first + i) for i in range(len(pages))))


def fib(fc_text, fc_end, ccp_text, cb_mac, places):
    """A Word 97 FIB whose table stream is 1Table, with each structure's place in it."""
    f = bytearray(0x400)
    f[0x00:0x02] = u16(0xA5EC)                       # wIdent
    f[0x02:0x04] = u16(0xC1)                         # nFib: Word 97
    f[0x06:0x08] = u16(0x0409)                       # lid
    f[0x0A:0x0C] = u16(0x0200)                       # fWhichTblStm: 1Table
    f[0x0C:0x0E] = u16(0xBF)                         # nFibBack
    f[0x18:0x1C] = u32(fc_text)
    f[0x1C:0x20] = u32(fc_end)
    f[0x20:0x22] = u16(14)                           # csw
    f[0x3E:0x40] = u16(22)                           # cslw
    f[0x40:0x44] = u32(cb_mac)
    f[0x4C:0x50] = u32(ccp_text)
    f[0x98:0x9A] = u16(0x5D)                         # cbRgFcLcb: Word 97's 93 pairs
    for index, (fc, lcb) in places.items():
        f[0x9A + 8 * index:0xA2 + 8 * index] = u32(fc) + u32(lcb)
    return f


class Word97:
    """
    A Word 97 document: its text in UTF-16 as one piece, the character and paragraph
    formatting in pages after it, and whatever else a test puts in the table stream,
    keyed by its place in the FIB's FibRgFcLcb97.
    """

    def __init__(self):
        self.paragraphs = []            # (istd, paragraph sprms, [(text, character sprms)])
        self.ahead = bytearray()        # WordDocument bytes between the FIB and the text
        self.table = {1: EMPTY_STSH, 15: ONE_FONT}
        self.data = None
        self.embedded = None            # streams of an object the document holds, by name
        self.template = False           # fDot, which makes it a .dot
        self.stories = {}               # characters in each story after the main text, by its count's place in the FIB

    def add(self, *runs, pap=b"", istd=0):
        """A paragraph of runs, each text or (text, character sprms), ending in its mark."""
        runs = [(run, b"") if isinstance(run, str) else run for run in runs]
        assert runs[-1][0][-1] in "\r\x07\x0c"
        self.paragraphs.append((istd, pap, runs))

    @property
    def cp(self):
        """The CP the next paragraph will start at."""
        return sum(len(text) for _, _, runs in self.paragraphs for text, _ in runs)

    def ahead_of_text(self, blob):
        """Puts bytes into WordDocument after the FIB, and answers their offset."""
        self.ahead += bytes(len(self.ahead) % 2)
        at = 0x400 + len(self.ahead)
        self.ahead += blob
        return at

    def build(self):
        text = "".join(t for _, _, runs in self.paragraphs for t, _ in runs)
        fc_text = 0x400 + len(self.ahead)
        fc_text += -fc_text % 16
        fc_end = fc_text + 2 * len(text)

        chp_runs, pap_runs, fc = [], [], fc_text
        for istd, pap, runs in self.paragraphs:
            start = fc
            for t, chp in runs:
                chp_runs.append((fc, fc + 2 * len(t), chp))
                fc += 2 * len(t)
            pap_runs.append((start, fc, u16(istd) + pap))
        chp_pages = fkp(chp_runs, 1, lambda grpprl: bytes([len(grpprl)]) + grpprl)
        pap_pages = fkp(pap_runs, 13, papx_in_fkp)

        first = -(-fc_end // 512)
        word = bytearray(512 * first)
        word[0x400:0x400 + len(self.ahead)] = self.ahead
        word[fc_text:fc_end] = text.encode("utf-16-le")
        for _, page in chp_pages + pap_pages:
            word += page

        parts = dict(self.table)
        parts[12] = bin_table(chp_pages, first, fc_end)
        parts[13] = bin_table(pap_pages, first + len(chp_pages), fc_end)
        parts[33] = bytes([2]) + u32(16) + u32(0) + u32(len(text)) + u16(0) + u32(fc_text) + u16(0)
        table, places = bytearray(), {}
        for index in sorted(parts):
            blob, lcb = parts[index] if isinstance(parts[index], tuple) else (parts[index], len(parts[index]))
            table += bytes(-len(table) % 16)
            places[index] = (len(table), lcb)
            table += blob

        word[0:0x400] = fib(fc_text, fc_end, len(text), len(word), places)
        for at, count in self.stories.items():
            word[at:at + 4] = u32(count)
        if self.stories:
            word[0x4C:0x50] = u32(len(text) - sum(self.stories.values()))
        if self.template:
            word[0x0A] |= 0x01
        streams = {"WordDocument": bytes(word), "1Table": bytes(table)}
        if self.data is not None:
            streams["Data"] = self.data
        return compound(streams, self.embedded)


def record(ver, inst, kind, body):
    """An Office Art record: its version and instance in a word, its type, its length, its body."""
    return u16(ver | inst << 4) + u16(kind) + u32(len(body)) + body


def float_picture(doc, anchor, png, width, height, blip=None):
    """
    Floats a PNG width by height twips at the anchor character at CP anchor, where Word
    keeps one: the picture in WordDocument, a blip store entry pointing at it in the
    drawing group, and a shape that shows it in the main text's drawing, placed by
    PlcSpaMom. The Office Art content is the group's container, then for each drawing a
    byte that says whose it is and the drawing's container.
    """
    uid = bytes(range(16))
    blip = blip or record(0, 0x6E0, 0xF01E, uid + b"\xff" + png)
    at = doc.ahead_of_text(blip)
    entry = record(2, 6, 0xF007, bytes([6, 6]) + uid + u16(0xFF) + u32(len(blip)) + u32(1) + u32(at) + bytes(4))
    group = record(15, 0, 0xF000,
                   record(0, 0, 0xF006, u32(1026) + u32(2) + u32(2) + u32(1) + u32(1) + u32(2)) +
                   record(15, 1, 0xF001, entry))
    patriarch = record(15, 0, 0xF004, record(1, 0, 0xF009, bytes(16)) + record(2, 0, 0xF00A, u32(1024) + u32(5)))
    picture = record(15, 0, 0xF004, record(2, 75, 0xF00A, u32(1025) + u32(0xA00)) +
                     record(3, 1, 0xF00B, u16(0x4104) + u32(1)))
    drawing = record(15, 0, 0xF002, record(0, 1, 0xF008, u32(2) + u32(1025)) +
                     record(15, 0, 0xF003, patriarch + picture))
    doc.table[50] = group + b"\x00" + drawing
    doc.table[40] = (u32(anchor) + u32(anchor + 1) +
                     u32(1025) + i32(0) + i32(0) + i32(width) + i32(height) + u16(0) + u32(0))


# ---------------------------------------------------------------------------
# The tests
# ---------------------------------------------------------------------------

def wait_for_text(page, words, timeout=20000):
    page.wait_for_function(
        "(words) => document.querySelector('.vw-paper > section') && "
        "document.querySelector('#container').textContent.includes(words)",
        arg=words, timeout=timeout,
    )


def test_a_floating_picture_is_drawn_from_the_drawing(viewer, page, made):
    """
    A floating picture is not in the text: its anchor character points into the drawing,
    whose shape names a blip store entry, whose picture Word keeps in WordDocument. Read
    as one run of records, the byte ahead of the drawing began a record and hid it, and
    the picture was looked for in the Data stream, so none was ever drawn.
    """
    doc = Word97()
    before = "A picture floats beside this paragraph. "
    doc.add(before, ("\x08", SPECIAL), "The words go on after its anchor.\r")
    float_picture(doc, len(before), (FIXTURES / "tiny.png").read_bytes(), 2880, 1440)
    viewer("prose.html", made("floating.doc", doc.build()))
    wait_for_text(page, "after its anchor")
    page.wait_for_function(
        "() => { const i = document.querySelectorAll('.vw-paper img');"
        "return i.length === 1 && i[0].complete && i[0].naturalWidth > 0; }",
        timeout=10000,
    )
    assert page.evaluate("() => document.querySelector('.vw-paper img').style.width") == "144pt"


def test_a_deflated_metafile_picture_is_drawn(viewer, page, made):
    """
    Word 97 keeps a WMF or EMF picture deflated, after a header of its own, and the page
    cannot draw a metafile anyway, so each was a box (#100). It is inflated and drawn by
    metafile.js.
    """
    import io
    import zipfile
    import zlib
    from PIL import Image
    with zipfile.ZipFile(FIXTURES / "word-metafiles.docx") as z:
        wmf = z.read("word/media/picture1.wmf")[22:]
    packed = zlib.compress(wmf)
    head = u32(len(wmf)) + i32(0) * 6 + u32(len(packed)) + bytes([0, 0xFE])
    doc = Word97()
    before = "A metafile floats beside this paragraph. "
    doc.add(before, ("\x08", SPECIAL), "The words go on after its anchor.\r")
    float_picture(doc, len(before), b"", 4320, 2880,
                  blip=record(0, 0x216, 0xF01B, bytes(range(16)) + head + packed))
    viewer("prose.html", made("metafile.doc", doc.build()))
    wait_for_text(page, "after its anchor")
    page.wait_for_function(
        "() => { const i = document.querySelectorAll('.vw-paper img');"
        "return i.length === 1 && i[0].src.startsWith('data:image/svg+xml') && i[0].complete && i[0].naturalWidth > 0; }",
        timeout=15000,
    )
    img = page.query_selector(".vw-paper img")
    img.scroll_into_view_if_needed()
    shot = Image.open(io.BytesIO(img.screenshot())).convert("RGB")
    colour = shot.getpixel((shot.width // 2, shot.height // 2))
    assert all(abs(a - b) <= 3 for a, b in zip(colour, (70, 130, 180))), colour
    assert page.query_selector(".vw-nopicture") is None


def test_a_deflated_metafile_that_inflates_past_any_real_one_is_a_box(viewer, page, made):
    """
    Deflate packs a run of zeros a thousand times over, so a crafted .doc of a few megabytes
    could inflate to gigabytes in the page and take it down. A blip inflating past 32 MiB, far
    past any real metafile's, is stopped there and marked. This one is the test's blue WMF
    with 40 MiB of zeros after it, which emf-converter would draw whole if it got that far.
    """
    import zipfile
    import zlib
    with zipfile.ZipFile(FIXTURES / "word-metafiles.docx") as z:
        wmf = z.read("word/media/picture1.wmf")[22:] + bytes(40 << 20)
    packed = zlib.compress(wmf, 9)
    head = u32(len(wmf)) + i32(0) * 6 + u32(len(packed)) + bytes([0, 0xFE])
    doc = Word97()
    before = "A metafile floats beside this paragraph. "
    doc.add(before, ("\x08", SPECIAL), "The words go on after its anchor.\r")
    float_picture(doc, len(before), b"", 4320, 2880,
                  blip=record(0, 0x216, 0xF01B, bytes(range(16)) + head + packed))
    viewer("prose.html", made("bomb.doc", doc.build()))
    wait_for_text(page, "after its anchor")
    page.wait_for_selector(".vw-paper .vw-nopicture", timeout=15000)
    assert page.query_selector(".vw-paper img[src^='data:image/svg+xml']") is None


def test_a_template_opens_as_the_document_it_would_make(viewer, page, made):
    """
    A .dot is a .doc whose FIB sets fDot, the lowest of the flags beside the ones that
    name the table stream and say there is a password. Only the password turns a file away.
    """
    doc = Word97()
    doc.template = True
    doc.add("Minutes of the meeting\r")
    viewer("prose.html", made("minutes.dot", doc.build()))
    wait_for_text(page, "Minutes of the meeting")
    assert not page.query_selector(".vw-error")


def test_a_run_at_twelve_points_is_not_drawn_at_the_size_of_normal(viewer, page, made):
    """Normal is 10 pt here, as the format has it where a stylesheet doesn't say."""
    doc = Word97()
    doc.add("Ten, ", ("twelve", sprm(0x4A43, u16(24))), (" and fourteen.\r", sprm(0x4A43, u16(28))))
    viewer("prose.html", made("sizes.doc", doc.build()))
    wait_for_text(page, "and fourteen")
    sizes = page.evaluate(
        "() => { const all = {}; const w = document.createTreeWalker(document.querySelector('.vw-paper p'), 4);"
        " while (w.nextNode()) all[w.currentNode.data.trim()] ="
        "   Math.round(parseFloat(getComputedStyle(w.currentNode.parentNode).fontSize) * 0.75);"
        " return all; }")
    assert sizes == {"Ten,": 10, "twelve": 12, "and fourteen.": 14}


def test_a_long_document_is_read_in_time_that_grows_with_its_length(viewer, page, made):
    """
    Twelve thousand paragraphs in one piece, as a file Word saved whole keeps them. The
    formatting of each paragraph was found by reading all of the piece's formatting
    pages again, so the time went as the square of the length: this file took twenty
    seconds, and takes well under one. The last paragraph's bold words, furthest into
    the pages, must still be bold.

    Measured against a shorter copy of itself rather than against a clock, so the
    answer is the same on a laptop and on a loaded runner. Six times the paragraphs
    is under six times the time when the time grows with the length, and less once
    the page's own start-up is counted in both; read the old way it is thirty-six.
    """
    def opened(paragraphs):
        doc = Word97()
        for n in range(1, paragraphs + 1):
            doc.add(f"Paragraph {n} of the long report, ", ("with a bold phrase", BOLD), " and plain words after it.\r")
        data = doc.build()
        started = time.monotonic()
        viewer("prose.html", made(f"long-{paragraphs}.doc", data))
        wait_for_text(page, f"Paragraph {paragraphs} of the long report", timeout=60000)
        return time.monotonic() - started

    short = opened(2000)
    long = opened(12000)
    assert long < 12 * short, \
        f"twelve thousand paragraphs took {long:.2f} s against {short:.2f} s for two thousand"
    last = page.evaluate(
        "() => { const ps = document.querySelectorAll('.vw-paper p');"
        "  const out = { count: ps.length };"
        "  for (const el of ps[ps.length - 1].querySelectorAll('span')) {"
        "    if (el.textContent === 'with a bold phrase') out.bold = getComputedStyle(el).fontWeight;"
        "  } out.plain = getComputedStyle(ps[ps.length - 1]).fontWeight; return out; }"
    )
    assert last == {"count": 12000, "bold": "700", "plain": "400"}


def test_a_row_whose_properties_are_kept_in_the_data_stream_keeps_its_table(viewer, page, made):
    """
    A row's properties outgrow its formatting page when it has many cells or borders,
    and are kept in the Data stream, with sprmPHugePapx pointing at them. MS-DOC numbers
    that sprm 0x6646 and only 0x6645 was followed, so such a row lost its column widths
    and borders, and its end mark became an empty paragraph under the table.
    """
    tc = u16(0) + u16(0) + bytes([8, 1, 1, 0]) * 4      # a one-point black line on each side
    definition = bytes([2]) + i16(0) + i16(2880) + i16(7200) + tc + tc
    row = IN_TABLE + ROW_END + sprm(0xD608, u16(len(definition) + 1) + definition)
    doc = Word97()
    doc.data = bytes(16) + u16(len(row)) + row
    doc.add("Left\x07", pap=IN_TABLE)
    doc.add("Right\x07", pap=IN_TABLE)
    doc.add("\x07", pap=sprm(0x6646, u32(16)))
    doc.add("Under the table.\r")
    viewer("prose.html", made("huge.doc", doc.build()))
    wait_for_text(page, "Under the table")
    drawn = page.evaluate(
        "() => ({"
        "  cols: [...document.querySelectorAll('.vw-paper col')].map(c => c.style.width),"
        "  cells: [...document.querySelectorAll('.vw-paper td')]"
        "    .map(td => [td.textContent.trim(), getComputedStyle(td).borderTopStyle]),"
        "  after: [...document.querySelectorAll('.vw-body > p')].map(p => p.textContent) })"
    )
    assert drawn == {
        "cols": ["144pt", "216pt"],
        "cells": [["Left", "solid"], ["Right", "solid"]],
        "after": ["Under the table."],
    }


def test_properties_in_the_data_stream_that_point_at_themselves_are_not_followed_round(viewer, page, made):
    """A damaged file's sprmPHugePapx can name the very bytes in the Data stream that hold it."""
    doc = Word97()
    loop = sprm(0x6646, u32(16))
    doc.data = bytes(16) + u16(len(loop)) + loop
    doc.add("A paragraph whose properties go round in a circle.\r", pap=loop)
    viewer("prose.html", made("circle.doc", doc.build()))
    wait_for_text(page, "go round in a circle")


def difat_that_names_itself(shift=12):
    """Asks for four thousand million FAT sectors, listed by a DIFAT sector that names itself as the next."""
    header = cfb_header(shift, 0xFFFFFFFF, 0, [0] * 109, first_difat=0, difat_count=1)
    return bytes(header) + bytes((2 << shift) - 512)


def directory_that_names_itself():
    """A directory sector whose FAT entry points back at it, of entries with the longest names allowed."""
    header = cfb_header(12, 1, 0, [1])
    directory = dir_entry("Root Entry", 5) + dir_entry("Thirty-one characters of a name", 2) * 31
    fat = u32(0) + u32(FATSECT) + u32(FREE) * 1022
    return bytes(header) + bytes(4096 - 512) + directory + fat


def root_longer_than_the_file():
    """A document whose streams all belong in the mini stream, which the root entry says is 4 GB."""
    doc = Word97()
    doc.add("A document whose root entry claims more than any phone holds.\r")
    data = bytearray(doc.build())
    root = 512 * (1 + struct.unpack_from("<I", data, 0x2C)[0])
    data[root + 120:root + 124] = u32(0xFFFFFFF0)
    data[0x38:0x3C] = u32(0xFFFFFFFF)
    return bytes(data)


TRAPS = {
    "difat-loop": difat_that_names_itself,
    "sectors-of-64k": lambda: difat_that_names_itself(shift=16),
    "directory-loop": directory_that_names_itself,
    "root-too-long": root_longer_than_the_file,
    "shorter-than-a-sector": lambda: bytes(cfb_header(12, 1, 0, [0])) + bytes(512),
}


@pytest.mark.parametrize("trap", list(TRAPS))
def test_a_compound_file_built_to_trap_its_reader_is_refused_at_once(viewer, page, made, trap):
    """
    The compound file's numbers were believed: sectors of any size to 64 KB, as many FAT
    sectors as the header asked for, chains stopped only by counting steps, and a root
    entry of any length. These files held the reader for seconds, filled hundreds
    of megabytes with a directory read over and over, or ended in a RangeError. Each is
    refused at once, in the reader's own words, timed in the page as well because the
    directory's cost is in memory and hardly shows on the clock of a whole page load.
    """
    data = TRAPS[trap]()
    viewer("prose.html", made("trap.doc", data))
    page.wait_for_selector(".vw-error", timeout=5000)
    assert "Word document" in page.text_content(".vw-error-detail")
    kind, took = page.evaluate(
        "(b) => { const buffer = Uint8Array.from(b).buffer; const started = performance.now();"
        "  try { vwReadDoc(buffer, document.createElement('div')); }"
        "  catch (e) { return [e.constructor.name, performance.now() - started]; }"
        "  return ['nothing', performance.now() - started]; }",
        list(data),
    )
    assert kind == "Error" and took < 100, f"{kind} after {took:.0f} ms"


def test_a_document_holding_a_slide_opens_as_the_document(viewer, page, made):
    """
    Word keeps an embedded slide's own streams in a storage of the document's, and any stream
    named as a presentation's was taken to say that the file is one, so the document opened as
    the outline of its slide and its words were nowhere.
    """
    doc = Word97()
    doc.add("Minutes of the meeting, with a slide below\r")
    doc.embedded = {"PowerPoint Document": b"", "Current User": b""}
    viewer("prose.html", made("minutes.doc", doc.build()))
    page.wait_for_selector(".vw-paper > section, .vw-error", timeout=10000)
    assert page.query_selector(".vw-error") is None
    assert "Minutes of the meeting" in page.text_content("#container")


def opened_reader(viewer, page):
    """The Word 97 reader's page, open on a text file so its functions can be called directly."""
    viewer("prose.html", "plain.txt")
    page.wait_for_function("() => typeof docLists === 'function' && typeof docStyle === 'function'")


def test_many_lists_and_overrides_are_matched_in_time_that_grows_with_their_number(viewer, page):
    """
    Each list override was matched to its list by reading every list, so a file of 32,000
    lists and 64,000 overrides, 1.9 MB of table, took seconds, growing with the product.
    """
    opened_reader(viewer, page)
    took, matched = page.evaluate(
        "() => { const lists = 32000, overrides = 64000;"
        "  const lfoAt = 0, lstAt = 4 + overrides * 16, b = new Uint8Array(lstAt + 2 + lists * 28);"
        "  const view = new DataView(b.buffer);"
        "  view.setUint32(lfoAt, overrides, true);"
        "  for (let i = 0; i < overrides; i++) view.setInt32(lfoAt + 4 + i * 16, i % lists, true);"
        "  view.setUint16(lstAt, lists, true);"
        "  for (let i = 0; i < lists; i++) { view.setInt32(lstAt + 2 + i * 28, i, true); b[lstAt + 2 + i * 28 + 26] = 1; }"
        "  const doc = { table: b, at: { lst: { fc: lstAt, lcb: 2 + lists * 28 }, lfo: { fc: lfoAt, lcb: lstAt } } };"
        "  const started = performance.now(); const out = docLists(doc);"
        "  return [performance.now() - started, out.lfo[lists + 5].lst === out.lst[5]]; }"
    )
    assert matched
    assert took < 500, f"{took:.0f} ms"


def test_styles_based_on_each_other_in_a_ring_are_read_without_running_out_of_stack(viewer, page):
    """Only a style based on itself was caught. Two based on each other recursed until the engine gave up."""
    opened_reader(viewer, page)
    sizes = page.evaluate(
        "() => { const doc = { table: new Uint8Array(0), defaultFtc: 0,"
        "    styles: { done: [], list: [{ base: 1 }, { base: 2 }, { base: 0 }] } };"
        "  return [0, 1, 2].map(i => docStyle(doc, i).chp.size); }"
    )
    assert sizes == [10, 10, 10]


# ---------------------------------------------------------------------------
# Lists
# ---------------------------------------------------------------------------

def level(nfc, text, start=1, flags=0, limit=0):
    """An LVL: how to number, from what, its fLegal (4) and fNoRestart (8), and its text, places in it by level."""
    places = bytes(i + 1 for i, c in enumerate(text) if ord(c) < 9)
    return (u32(start) + bytes([nfc, flags]) + places.ljust(9, b"\0") + bytes(9) + bytes([0, 0, limit, 0]) +
            u16(len(text)) + text.encode("utf-16-le"))


def one_list(doc, levels, overrides):
    """
    Puts one list of nine levels in the document, and the overrides its paragraphs name, counted
    from one. An override is {level: start}, or {level: LVL} where it replaces the level.
    """
    head = u16(1) + i32(77) + u32(77) + u16(0xFFF) * 9 + bytes(2)
    levels = levels + [level(0, chr(i) + ".") for i in range(len(levels), 9)]
    doc.table[73] = (head + b"".join(levels), len(head))
    lfo = b"".join(i32(77) + bytes(8) + bytes([len(over), 0, 0, 0]) for over in overrides)
    data = b""
    for over in overrides:
        data += u32(0xFFFFFFFF)
        for at, how in over.items():
            data += i32(how) + u32(at | 0x10) if isinstance(how, int) else i32(-1) + u32(at | 0x20) + how
    doc.table[74] = u32(len(overrides)) + lfo + data


def listed(viewer, page, made, doc, items):
    """The labels drawn for items, each the override it is under, counted from one, and its level."""
    for ilfo, ilvl in items:
        doc.add("Item\r", pap=sprm(0x260A, bytes([ilvl])) + sprm(0x460B, u16(ilfo)))
    doc.add("After the list.\r")
    viewer("prose.html", made("list.doc", doc.build()))
    wait_for_text(page, "After the list.")
    return page.eval_on_selector_all(".vw-paper .vw-label", "ls => ls.map(l => l.textContent.trim())")


def test_an_override_that_replaces_a_levels_format_is_followed(viewer, page, made):
    """Each override's data opens with a CP, whether or not it replaces anything, and it was read as a level."""
    doc = Word97()
    one_list(doc, [], [{}, {0: level(4, "\0)")}])
    assert listed(viewer, page, made, doc, [(2, 0), (2, 0)]) == ["a)", "b)"]


def test_a_list_restarted_at_one_starts_again_and_one_only_continued_does_not(viewer, page, made):
    """Word restarts a list with an override that gives a start, and continues one with an override that gives none."""
    doc = Word97()
    one_list(doc, [], [{}, {0: 1}, {}])
    assert listed(viewer, page, made, doc, [(1, 0), (1, 0), (2, 0), (2, 0), (3, 0), (2, 0)]) == \
        ["1.", "2.", "1.", "2.", "3.", "4."]


# ---------------------------------------------------------------------------
# Notes
# ---------------------------------------------------------------------------

def test_a_footnote_marked_by_hand_keeps_its_words_and_takes_no_number(viewer, page, made):
    """
    A note marked with a star is called by the star itself and not by the character that stands for
    a number, so its words were nowhere. The numbered note after it is still the first.
    """
    doc = Word97()
    doc.add("Prices rose*, and", ("\x02", SPECIAL), " wages did not.\r")
    main = doc.cp
    doc.add("* Provisional figures.\r")
    second = doc.cp - main
    doc.add(("\x02", SPECIAL), " Before tax.\r")
    end = doc.cp - main
    doc.add("\r")
    doc.stories = {0x50: doc.cp - main}
    doc.table[2] = u32(11) + u32(17) + u32(main) + u16(0) + u16(1)
    doc.table[3] = u32(0) + u32(second) + u32(end) + u32(end + 1)
    viewer("prose.html", made("notes.doc", doc.build()))
    wait_for_text(page, "wages did not")
    assert page.text_content(".vw-body > p") == "Prices rose*, and1 wages did not."
    notes = page.eval_on_selector_all(".vw-notes > div", "ns => ns.map(n => n.textContent)")
    assert [" ".join(n.split()) for n in notes] == ["* Provisional figures.", "1 Before tax."]


# ---------------------------------------------------------------------------
# Right to left
# ---------------------------------------------------------------------------

RTL = sprm(0x2441)              # sprmPFBiDi


@pytest.mark.parametrize("pap, align, margins", [
    (sprm(0x2461, b"\x00"), "right", ["0px", "0px"]),
    (sprm(0x2461, b"\x02"), "left", ["0px", "0px"]),
    (sprm(0x2403, b"\x00"), "left", ["0px", "0px"]),
    (sprm(0x845E, i16(1440)) + sprm(0x845D, i16(720)), "start", ["48px", "96px"]),
    (sprm(0x840F, i16(1440)) + sprm(0x840E, i16(720)), "start", ["96px", "48px"]),
], ids=["start", "end", "left-of-the-page", "from-the-start", "from-the-left-of-the-page"])
@pytest.mark.parametrize("last", [False, True], ids=["said-first", "said-last"])
def test_a_right_to_left_paragraph_is_aligned_and_indented_from_its_own_start(viewer, page, made, pap, align, margins, last):
    """MS-DOC calls sprmPJc and sprmPDxaLeft logical, and sprmPJc80 and sprmPDxaLeft80, Word 97's own, physical."""
    doc = Word97()
    doc.add("\u05e9\u05dc\u05d5\u05dd\r", pap=pap + RTL if last else RTL + pap)
    viewer("prose.html", made("rtl.doc", doc.build()))
    wait_for_text(page, "\u05e9\u05dc\u05d5\u05dd")
    drawn = page.evaluate("() => { const s = getComputedStyle(document.querySelector('.vw-body p'));"
                          " return [s.direction, s.textAlign, [s.marginLeft, s.marginRight]]; }")
    assert drawn == ["rtl", align, margins]


# ---------------------------------------------------------------------------
# Tables
# ---------------------------------------------------------------------------

def table_row(doc, words, edges, *extra, pap=()):
    """
    A row of one cell for each of words, between edges in twips, black lines round each. extra is
    more sprms for the row, and pap sprms for the paragraph in each cell.
    """
    tc = u16(0) + u16(0) + bytes([8, 1, 1, 0]) * 4
    definition = bytes([len(words)]) + b"".join(i16(x) for x in edges) + tc * len(words)
    for i, word in enumerate(words):
        doc.add(word + "\x07", pap=IN_TABLE + b"".join(pap[i:i + 1]))
    doc.add("\x07", pap=IN_TABLE + ROW_END + sprm(0xD608, u16(len(definition) + 1) + definition) + b"".join(extra))


@pytest.mark.parametrize("code, shaded", [(0xD62D, [True, True, True, False]), (0xD62E, [True, False, True, False])],
                         ids=["sprmTSetShd", "sprmTSetShdOdd"])
def test_shading_set_on_a_run_of_cells_is_drawn(viewer, page, made, code, shaded):
    """Its shading is the ten-byte one, two colours and a pattern, and the first two bytes were read as the old one."""
    doc = Word97()
    red = bytes([0, 0, 0, 0xFF]) + bytes([0xFF, 0, 0, 0]) + u16(0)
    table_row(doc, ["A", "B", "C", "D"], [0, 1440, 2880, 4320, 5760], sprm(code, bytes([12, 0, 3]) + red))
    doc.add("Under the table.\r")
    viewer("prose.html", made("shade.doc", doc.build()))
    wait_for_text(page, "Under the table.")
    fills = page.eval_on_selector_all(".vw-paper td", "ts => ts.map(t => getComputedStyle(t).backgroundColor)")
    assert [fill == "rgb(255, 0, 0)" for fill in fills] == shaded, fills


def test_a_row_that_starts_further_right_is_drawn_there(viewer, page, made):
    """Its first cell went under the first column, whatever its own edges said."""
    doc = Word97()
    table_row(doc, ["A", "B", "C"], [0, 1440, 2880, 4320])
    table_row(doc, ["D"], [2880, 4320])
    table_row(doc, ["E", "F"], [1440, 2880, 4320])
    doc.add("Under the table.\r")
    viewer("prose.html", made("rows.doc", doc.build()))
    wait_for_text(page, "Under the table.")
    left = page.evaluate("() => { const all = {}; for (const t of document.querySelectorAll('.vw-paper td'))"
                         " if (t.textContent) all[t.textContent] = Math.round(t.getBoundingClientRect().left); return all; }")
    assert left["D"] == left["C"] > left["B"] == left["E"] > left["A"]
    assert left["F"] == left["C"]


def test_a_page_break_part_way_through_a_row_leaves_the_row_whole(viewer, page, made):
    """
    Page break before, on a paragraph in a row's second cell, put the first cell on one sheet as a
    table of its own and the second on the next. At the start of a row it still breaks the page.
    """
    doc = Word97()
    doc.add("Over the table.\r")
    breaks = sprm(0x2407)
    table_row(doc, ["A", "B"], [0, 1440, 2880], pap=[b"", breaks])
    table_row(doc, ["C", "D"], [0, 1440, 2880], pap=[breaks])
    doc.add("Under the table.\r")
    viewer("prose.html", made("row.doc", doc.build()))
    wait_for_text(page, "Under the table.")
    rows = page.eval_on_selector_all(
        ".vw-paper > section", "ss => ss.map(s => [...s.querySelectorAll('tr')].map(r => [...r.cells].map(c => c.textContent)))")
    assert rows == [[["A", "B"]], [["C", "D"]]]


# ---------------------------------------------------------------------------
# Fields
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("text, shown", [
    ('\x13INCLUDETEXT "a.doc"\x14One \x13XE "index"\x15two\x15 three', "One two three"),
    ("\x13IF \x13PAGE\x147\x15 = 7 \x14One\x15 two", "One two"),
    ("One \x13XE \x13PAGE\x147\x15 \x15two", "One two"),
], ids=["no-result-inside-a-result", "a-field-inside-a-code", "no-result-around-one"])
def test_a_field_hides_its_own_code_and_nothing_around_it(viewer, page, made, text, shown):
    """An index entry has a code and no result, and one inside a field's result hid the rest of that result."""
    doc = Word97()
    doc.add(text + ".\r")
    doc.add("After the fields.\r")
    viewer("prose.html", made("fields.doc", doc.build()))
    wait_for_text(page, "After the fields.")
    assert page.text_content(".vw-body > p") == shown + "."


def test_a_link_leads_to_its_website_mail_or_phone_and_any_other_nowhere(viewer, page, made):
    """
    A tap on the first three is offered to the reader by the app (#91). A link can hold another
    field, a contents entry its page number, and can run on into the next paragraph.
    """
    doc = Word97()
    for code, words in [('"https://example.invalid/ferry" \\l "times"', "web"), ("mailto:keeper@example.invalid", "mail"),
                        ('"tel:+15550100"', "phone"), ('"..\\\\a.doc"', "file"), ('"javascript:alert(1)"', "script")]:
        doc.add(f"\x13HYPERLINK {code} \x14{words}\x15 plain\r")
    doc.add('\x13 HYPERLINK \\l "_Toc1" \x14Contents\t\x13 PAGEREF _Toc1 \x147\x15 end\x15 plain\r')
    doc.add('\x13HYPERLINK "http://example.invalid"\x14one\r')
    doc.add("two\x15 plain\r")
    viewer("prose.html", made("links.doc", doc.build()))
    wait_for_text(page, "two plain")
    links = page.eval_on_selector_all(".vw-paper a", "as => as.map(a => [a.textContent, a.getAttribute('href')])")
    assert links == [
        ["web", "https://example.invalid/ferry#times"],
        ["mail", "mailto:keeper@example.invalid"],
        ["phone", "tel:+15550100"],
        ["file", None],
        ["script", None],
        ["Contents\t7 end", None],
        ["one", "http://example.invalid"],
        ["two", "http://example.invalid"],
    ]


def test_a_word_95_file_shows_what_its_fields_show_and_keeps_its_line_breaks(viewer, page, made):
    """
    Its text is in one byte a character, straight after a FIB laid out otherwise, and is all that is
    read of it. The codes of its fields were read out with it, and a line break ran two words together.
    """
    text = b"Page \x13 PAGE \x147\x15 of it\rOne\x0bTwo\r\rLast\r"
    word = bytearray(0x300)
    word[0x00:0x04] = u16(0xA5DC) + u16(0x68)            # wIdent, and Word 95's nFib
    word[0x06:0x08] = u16(0x0409)
    word[0x18:0x20] = u32(0x300) + u32(0x300 + len(text))
    word[0x34:0x38] = u32(len(text))
    viewer("prose.html", made("old.doc", compound({"WordDocument": bytes(word) + text})))
    wait_for_text(page, "Last")
    lines = page.eval_on_selector_all(".vw-body > p", "ps => ps.map(p => p.innerText)")
    assert lines[:4] == ["Page 7 of it", "One\nTwo", "", "Last"]


# ---------------------------------------------------------------------------
# Styles
# ---------------------------------------------------------------------------

def style(name, chpx, base=0xFFF, paragraph=False):
    """An STD of a character style, or of a paragraph style, that sets character sprms, after its length."""
    raw = name.encode("utf-16-le")
    upx = (u16(2) + u16(0) if paragraph else b"") + u16(len(chpx)) + chpx + bytes(len(chpx) % 2)
    std = (u16(0xFFE) + u16((1 if paragraph else 2) | base << 4) + u16(2 if paragraph else 1) + u16(0) + u16(0) +
           u16(len(name)) + raw + bytes(2) + upx)
    return u16(len(std)) + std


def font(name):
    raw = name.encode("utf-16-le") + b"\0\0"
    return bytes([40 + len(raw) - 1, 0x02]) + u16(400) + bytes(36) + raw


def test_a_character_style_changes_what_it_says_and_nothing_else(viewer, page, made):
    """
    What a character style sets was told by comparing it with the format's defaults, so a bold one
    took the text to the document's default font, and one that set 10 pt, the default, did nothing.
    """
    doc = Word97()
    styles = [style("Normal", sprm(0x4A43, u16(24)) + sprm(0x4A4F, u16(2)), paragraph=True), style("Strong", BOLD),
              style("Small", sprm(0x4A43, u16(20))), style("Small strong", BOLD, base=2)]
    # Of the three fonts the second is the document's default, and Normal is set in the third
    doc.table[1] = u16(18) + u16(len(styles)) + u16(10) + u16(0) * 4 + u16(1) + u16(0) * 2 + b"".join(styles)
    doc.table[15] = u16(3) + u16(0) + font("Georgia") + font("Arial") + font("Courier New")
    doc.add("plain ", ("strong ", sprm(0x4A30, u16(1))), ("small ", sprm(0x4A30, u16(2))),
            ("both", sprm(0x4A30, u16(3))), ".\r")
    viewer("prose.html", made("styles.doc", doc.build()))
    wait_for_text(page, "both.")
    drawn = page.evaluate(
        "() => { const all = {}; const w = document.createTreeWalker(document.querySelector('.vw-paper p'), 4);"
        " while (w.nextNode()) { const s = getComputedStyle(w.currentNode.parentNode);"
        "   all[w.currentNode.data.trim()] = [s.fontWeight, Math.round(parseFloat(s.fontSize) * 0.75), s.fontFamily]; }"
        " return all; }")
    courier = '"Courier New", monospace'
    assert drawn == {"plain": ["400", 12, courier], "strong": ["700", 12, courier], "small": ["400", 10, courier],
                     "both": ["700", 10, courier], ".": ["400", 12, courier]}


# ---------------------------------------------------------------------------
# Lists that count otherwise
# ---------------------------------------------------------------------------

def test_legal_numbering_counts_in_digits_under_a_level_that_does_not(viewer, page, made):
    """Word's Article and Section list: Article I. over Section 1.01, whose second number has a nought in front."""
    doc = Word97()
    one_list(doc, [level(1, "Article \0."), level(22, "Section \0.\1", flags=4), level(4, "(\0-\1-\2)", flags=4)], [{}])
    assert listed(viewer, page, made, doc, [(1, 0), (1, 0), (1, 1), (1, 1), (1, 2)]) == \
        ["Article I.", "Article II.", "Section 2.01", "Section 2.02", "(2-02-1)"]


@pytest.mark.parametrize("flags, limit, labels", [
    (0, 0, ["1.", "a.", "i.", "i.", "2.", "a.", "i."]),
    (8, 0, ["1.", "a.", "i.", "ii.", "2.", "a.", "iii."]),
    (8, 1, ["1.", "a.", "i.", "ii.", "2.", "a.", "i."]),
], ids=["restarts", "never", "only-under-the-first"])
def test_a_level_starts_again_under_the_levels_it_says(viewer, page, made, flags, limit, labels):
    """fNoRestart, with ilvlRestartLim the first of the levels after which the count runs on."""
    doc = Word97()
    one_list(doc, [level(0, "\0."), level(4, "\1."), level(2, "\2.", flags=flags, limit=limit)], [{}])
    items = [(1, 0), (1, 1), (1, 2), (1, 1), (1, 2), (1, 0), (1, 1), (1, 2)]
    drawn = listed(viewer, page, made, doc, items)
    assert drawn[:3] + drawn[4:] == labels


# ---------------------------------------------------------------------------
# Sections
# ---------------------------------------------------------------------------

LANDSCAPE = sprm(0x301D, b"\x02") + sprm(0xB01F, u16(15840)) + sprm(0xB020, u16(12240))
CONTINUOUS = sprm(0x3009, b"\x00")


def sectioned(doc, sections, headers=()):
    """
    A document of sections, each its section sprms and its paragraphs, whose last mark but the
    last section's becomes the section's end. headers gives each its odd-page header, "" for one
    with no story, which is the section before's.
    """
    ends, sepx = [], []
    for at, (sprms, paragraphs) in enumerate(sections):
        for n, words in enumerate(paragraphs):
            ended = n == len(paragraphs) - 1 and at < len(sections) - 1
            doc.add(words + ("\x0c" if ended else "\r"))
        ends.append(doc.cp)
        sepx.append(doc.ahead_of_text(u16(len(sprms)) + sprms))
    if headers:
        main, cps = doc.cp, [0] * 7
        for words in headers:
            cps.append(cps[-1])                          # the even pages' header
            if words:
                doc.add(words + "\r")
                doc.add("\r")
            cps += [doc.cp - main] * 5
        doc.add("\r")
        doc.stories = {0x54: doc.cp - main}
        doc.table[11] = b"".join(u32(cp) for cp in cps) + u32(doc.cp - main)
    doc.table[6] = (u32(0) + b"".join(u32(cp) for cp in ends) +
                    b"".join(u16(0) + u32(fc) + u16(0) + u32(0xFFFFFFFF) for fc in sepx))


def sheets(page):
    """Each sheet's width and height in points, its left margin, its header and its paragraphs."""
    return page.eval_on_selector_all(
        ".vw-paper > section",
        "ss => ss.map(s => [parseFloat(s.style.width), parseFloat(s.style.minHeight), parseFloat(s.style.paddingLeft),"
        "  (s.querySelector('.vw-header') || s.firstChild).textContent.trim(),"
        "  [...s.querySelectorAll('.vw-body > p')].map(p => p.textContent)])")


def test_each_section_is_drawn_on_its_own_paper_under_its_own_header(viewer, page, made):
    """
    Every sheet was drawn on the first section's. A landscape section gives its paper as it is
    turned, 11 inches by 8.5, and was turned back by the word for it. One with no header of its
    own has the header of the section before.
    """
    doc = Word97()
    wide = LANDSCAPE + sprm(0xB021, u16(720))
    sectioned(doc, [(b"", ["One"]), (wide, ["Two", "page\x0cbroken"]), (b"", ["Three"])], ["First", "Second", ""])
    viewer("prose.html", made("sections.doc", doc.build()))
    wait_for_text(page, "Three")
    assert sheets(page) == [
        [612, 792, 90, "First", ["One"]],
        [792, 612, 36, "Second", ["Two", "page"]],
        [792, 612, 36, "Second", ["broken"]],
        [612, 792, 90, "Second", ["Three"]],
    ]
    # Printed, each on paper of its own shape
    boxes = re.findall(rb"/MediaBox\s*\[0 0 ([\d.]+) ([\d.]+)\]", page.pdf(prefer_css_page_size=True))
    assert [(round(float(w)), round(float(h))) for w, h in boxes] == [(612, 792), (792, 612), (792, 612), (612, 792)]


def test_a_section_that_runs_on_starts_no_sheet_of_its_own(viewer, page, made):
    """
    Text in columns has a continuous break on each side of it, and each started a new page. The
    break is the kind the section after it asks for, and one on other paper starts a page whatever
    it asks. A page break after one that runs on starts a page of that section's.
    """
    doc = Word97()
    sectioned(doc, [(b"", ["One"]), (CONTINUOUS + sprm(0xB021, u16(720)), ["Two", "page\x0cbroken"]), (b"", ["Three"]),
                    (CONTINUOUS + LANDSCAPE, ["Four"])])
    viewer("prose.html", made("continuous.doc", doc.build()))
    wait_for_text(page, "Four")
    assert [[sheet[0], sheet[2], sheet[4]] for sheet in sheets(page)] == [
        [612, 90, ["One", "Two", "page"]],
        [612, 36, ["broken"]],
        [612, 90, ["Three"]],
        [792, 90, ["Four"]],
    ]
