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
