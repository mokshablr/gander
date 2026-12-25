package com.arjun.gander

import java.io.InputStream

/**
 * Fills [into] with the next [count] bytes and answers how many came, fewer only where the stream
 * ended first. InputStream.readNBytes does this from API 33.
 */
internal fun InputStream.readUpTo(into: ByteArray, count: Int = into.size): Int {
    var have = 0
    while (have < count) {
        val n = read(into, have, count - have)
        if (n < 0) break
        have += n
    }
    return have
}

/** The first [size] bytes of a stream, or all of a shorter one. */
internal fun InputStream.head(size: Int): ByteArray {
    val bytes = ByteArray(size)
    return bytes.copyOf(readUpTo(bytes))
}

/** A stream that reads into an array, and a single byte through that. */
internal abstract class ArrayInputStream : InputStream() {

    override fun read(): Int {
        val one = ByteArray(1)
        return if (read(one, 0, 1) < 0) -1 else one[0].toInt() and 0xFF
    }

    // InputStream's own calls read() for each byte, which here would call it back for ever
    abstract override fun read(b: ByteArray, off: Int, len: Int): Int
}
