package com.arjun.gander

import java.io.File
import java.io.RandomAccessFile
import java.util.Locale

/**
 * The fixture documents, reachable as real files.
 *
 * tests/fixtures/files is on the unit test classpath (wired in
 * app/build.gradle.kts), but a classpath resource is not a file and several
 * things under test want a file descriptor. So each one is copied out on first
 * use into a directory that lasts for the JVM.
 */
internal object Fixtures {

    private val dir: File by lazy {
        File.createTempFile("gander-fixtures", "").let { probe ->
            probe.delete()
            probe.apply { mkdirs() }
        }
    }

    /** The fixture named [name], extracted once and reused. */
    fun file(name: String): File {
        val out = File(dir, name)
        if (!out.exists()) {
            val bytes = requireNotNull(
                Fixtures::class.java.classLoader?.getResourceAsStream(name)
            ) { "No fixture named $name. Run tests/fixtures/make_fixtures.py." }
                .use { it.readBytes() }
            out.writeBytes(bytes)
        }
        return out
    }

    fun bytes(name: String): ByteArray = file(name).readBytes()

    /** A file of [size] bytes made on the spot, for the 16 MB range threshold, too large to commit. */
    fun sized(name: String, size: Int): File {
        val out = File(dir, "sized-$size-$name")
        if (out.length().toInt() != size) out.writeBytes(ByteArray(size) { 'a'.code.toByte() })
        return out
    }
}

/** What the zip [file] holds, its names read as on a phone set to [locale]. */
internal fun zipEntries(file: File, locale: Locale = Locale.US): List<ArchiveEntry> {
    val raf = RandomAccessFile(file, "r")
    return ZipSource(raf.channel, 0, raf.length(), raf).use { ZipReader.entries(it, locale) }
}
