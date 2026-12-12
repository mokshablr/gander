package io.github.shashwat42.binder

import android.content.ContentProvider
import android.content.ContentValues
import android.database.Cursor
import android.database.MatrixCursor
import android.net.Uri
import android.os.Bundle
import android.os.ParcelFileDescriptor
import android.provider.DocumentsContract
import android.provider.OpenableColumns
import java.io.File
import java.io.FileNotFoundException
import java.nio.file.Files
import org.robolectric.Robolectric

/**
 * A place the save screen writes to, with each document a file on disk, opened in the mode asked
 * for. So "w" empties a file as Android's storage does, which is what Save a copy must not do to
 * one already there.
 */
internal class DiskDocumentsProvider : ContentProvider() {

    companion object {
        const val AUTHORITY = "test.disk"

        fun install(): DiskDocumentsProvider =
            Robolectric.buildContentProvider(DiskDocumentsProvider::class.java)
                .create(AUTHORITY)
                .get()
    }

    private val dir: File by lazy { Files.createTempDirectory("disk-documents").toFile().apply { deleteOnExit() } }

    /** The documents deleted, by id. */
    val deleted = mutableListOf<String>()

    /** Whether a query lists a document's size, which some providers leave out. */
    var listsSizes = true

    /** Whether a query lists every size as 0, as a provider that has the size wrong does. */
    var listsZero = false

    fun uri(id: String): Uri = DocumentsContract.buildDocumentUri(AUTHORITY, id)

    /** A document [id] holding [bytes]; an empty one is what the save screen makes for a new name. */
    fun put(id: String, bytes: ByteArray = ByteArray(0)): Uri {
        File(dir, id).writeBytes(bytes)
        return uri(id)
    }

    /** What document [id] holds now, or null once it is gone. */
    fun bytes(id: String): ByteArray? = File(dir, id).takeIf { it.exists() }?.readBytes()

    private fun fileFor(uri: Uri): File = File(dir, DocumentsContract.getDocumentId(uri))

    override fun onCreate() = true

    override fun query(
        uri: Uri,
        projection: Array<out String>?,
        selection: String?,
        selectionArgs: Array<out String>?,
        sortOrder: String?
    ): Cursor? {
        val file = fileFor(uri)
        if (!file.exists()) return null
        val columns = projection ?: arrayOf(OpenableColumns.DISPLAY_NAME, OpenableColumns.SIZE)
        return MatrixCursor(columns).apply {
            addRow(
                columns.map { column ->
                    when (column) {
                        OpenableColumns.DISPLAY_NAME -> file.name
                        OpenableColumns.SIZE -> if (!listsSizes) null else if (listsZero) 0L else file.length()
                        else -> null
                    }
                }.toTypedArray<Any?>()
            )
        }
    }

    override fun openFile(uri: Uri, mode: String): ParcelFileDescriptor {
        val file = fileFor(uri)
        if (!file.exists()) throw FileNotFoundException(uri.toString())
        return ParcelFileDescriptor.open(file, ParcelFileDescriptor.parseMode(mode))
    }

    /** DocumentsContract.deleteDocument, which asks under this hidden name. */
    override fun call(method: String, arg: String?, extras: Bundle?): Bundle? {
        if (method != "android:deleteDocument") return null
        @Suppress("DEPRECATION")
        val uri = extras?.getParcelable<Uri>("uri") ?: return null
        deleted += DocumentsContract.getDocumentId(uri)
        fileFor(uri).delete()
        return Bundle()
    }

    override fun getType(uri: Uri): String? = null
    override fun insert(uri: Uri, values: ContentValues?): Uri? = null
    override fun delete(uri: Uri, selection: String?, args: Array<out String>?) = 0
    override fun update(
        uri: Uri,
        values: ContentValues?,
        selection: String?,
        args: Array<out String>?
    ) = 0
}
