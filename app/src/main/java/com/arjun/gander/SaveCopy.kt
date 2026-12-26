package com.arjun.gander

import android.app.Activity
import android.content.ContentResolver
import android.content.Context
import android.content.Intent
import android.net.Uri
import android.os.Handler
import android.os.Looper
import android.provider.DocumentsContract
import android.provider.OpenableColumns
import android.view.View
import android.widget.Toast
import androidx.activity.result.contract.ActivityResultContracts
import com.google.android.material.progressindicator.LinearProgressIndicator
import java.util.concurrent.Executors

/**
 * Save a copy: the open file written wherever the reader pointed the picker, with the bar under
 * the toolbar saying how far along it is.
 *
 * No permission is involved. The picker returns a write grant for the single
 * document it just created and for nothing around it, which is the same shape
 * of grant the home screen already takes for folders, and it is why this can
 * exist in an app whose permission list has to stay empty.
 */
internal class SaveCopy(private val activity: Activity) {

    /** A copy being written, and how far along it is, or null until its file's length is known. */
    internal class Running(var percent: Int? = null)

    /** The copies being written, oldest first, since a second can be started before the first is done. */
    @androidx.annotation.VisibleForTesting
    internal val running = mutableListOf<Running>()

    /**
     * Whether a copy is reporting on the bar under the toolbar. A zip's list waits on the
     * same bar and leaves it alone meanwhile.
     */
    val saving get() = running.isNotEmpty()

    /** The bar for the newest copy still being written, or gone once there is none. */
    private fun draw(bar: LinearProgressIndicator) {
        if (activity.isDestroyed) return
        val newest = running.lastOrNull()
        val percent = newest?.percent
        when {
            newest == null -> bar.visibility = View.GONE
            // A spinner until the file's length is known
            percent == null -> {
                bar.isIndeterminate = true
                bar.visibility = View.VISIBLE
            }
            bar.isIndeterminate -> {
                bar.max = 100
                bar.progress = percent
                bar.isIndeterminate = false
            }
            else -> bar.setProgressCompat(percent, true)
        }
    }

    /** Copies [src] to [dest], the document the picker made. */
    fun copy(src: Uri, dest: Uri) {
        // Off the main thread. A document is small enough that it would not matter,
        // but Gander opens video too, and copying a few hundred megabytes inline is
        // an ANR rather than a slow save.
        val app = activity.applicationContext
        val main = Handler(Looper.getMainLooper())
        val bar = activity.findViewById<LinearProgressIndicator>(R.id.saveProgress)

        val copy = Running()
        running += copy
        draw(bar)

        // Shut down immediately after submitting: the already-queued copy still
        // runs to completion, and the worker thread ends with it instead of idling
        // for the life of the process once per save
        val worker = Executors.newSingleThreadExecutor()
        worker.execute {
            // Asked once, up front, and here: a provider may have to fetch or unpack the file to
            // answer. One that can't say keeps the spinner rather than a bar that would have to
            // invent a position.
            val total = documentLength(app, src)
            if (total > 0L) {
                main.post {
                    copy.percent = 0
                    draw(bar)
                }
            }
            var shown = -1
            val result = writeCopy(activity.contentResolver, src, dest) { copied ->
                if (total > 0L) {
                    // Whole percent only: a 500 MB file would otherwise post thousands
                    // of updates nobody can see
                    val percent = ((copied * 100) / total).toInt()
                    if (percent != shown) {
                        shown = percent
                        main.post {
                            copy.percent = percent
                            draw(bar)
                        }
                    }
                }
            }
            main.post {
                running -= copy
                draw(bar)
                Toast.makeText(
                    app,
                    when (result) {
                        CopyResult.SAVED -> savedMessage(app, dest)
                        CopyResult.TAKEN -> app.getString(R.string.save_copy_taken)
                        CopyResult.FAILED -> app.getString(R.string.save_copy_failed)
                    },
                    Toast.LENGTH_SHORT
                ).show()
            }
        }
        worker.shutdown()
    }
}

/** Copy saved, and where, as the save screen named the place, when that can be read. */
internal fun savedMessage(context: Context, dest: Uri): String =
    placeOf(context, dest)?.let { context.getString(R.string.save_copy_done_in, it) }
        ?: context.getString(R.string.save_copy_done)

/**
 * The folder the save screen wrote a copy to, by the name it showed there, or null when none can be
 * read. Android gives Gander only the copy's own address, never the folder's, so it is read from
 * that: the folder in the address on the phone's storage or an SD card, Downloads for a copy there
 * whose address has no folder in it, and for a place another app keeps, such as Drive, that app's
 * name. Null at a storage's top, which the save screen names by the phone's model, and for
 * anything else.
 */
private fun placeOf(context: Context, where: Uri): String? {
    val authority = where.authority ?: return null
    val id = runCatching { DocumentsContract.getDocumentId(where) }.getOrNull() ?: return null
    return when (authority) {
        EXTERNAL_STORAGE_AUTHORITY -> folderOf(id.substringAfter(':', ""))
        DOWNLOADS_AUTHORITY ->
            if (id.startsWith("raw:")) folderOf(id.removePrefix("raw:")) else context.getString(R.string.save_copy_downloads)
        MEDIA_DOCUMENTS -> null
        else -> runCatching {
            val pm = context.packageManager
            pm.resolveContentProvider(authority, 0)?.applicationInfo
                ?.takeIf { it.packageName != context.packageName }
                ?.loadLabel(pm)?.toString()
        }.getOrNull()
    }?.trim()?.takeIf { it.isNotEmpty() }
}

/** The last folder in [path], a file's, or null for a file at the top. */
private fun folderOf(path: String): String? =
    path.trimEnd('/').substringBeforeLast('/', "").substringAfterLast('/').ifEmpty { null }

private const val MEDIA_DOCUMENTS = "com.android.providers.media.documents"

/** What came of [writeCopy]. */
internal enum class CopyResult { SAVED, TAKEN, FAILED }

/**
 * Copies [src] to [dest], calling [copied] with the bytes written so far, but only into an empty
 * file that isn't [src]. The save screen lets a reader pick a file that is already there, the open
 * one included. Written into, a longer file keeps its old end after the copy, and a provider that
 * empties a file opened to write loses the open one before a byte is read, so such a file is
 * refused as [CopyResult.TAKEN] and left as it was.
 */
internal fun writeCopy(
    resolver: ContentResolver,
    src: Uri,
    dest: Uri,
    copied: (Long) -> Unit = {}
): CopyResult {
    if (sameDocument(src, dest) || !holdsNothing(resolver, dest)) return CopyResult.TAKEN
    val written = runCatching {
        resolver.openInputStream(src).use { input ->
            resolver.openOutputStream(dest).use { output ->
                val from = checkNotNull(input)
                val to = checkNotNull(output)
                // copyTo would be one line, but it says nothing on the way through, and the
                // bar is there to say how far along a large file is
                val buffer = ByteArray(64 * 1024)
                var total = 0L
                while (true) {
                    val read = from.read(buffer)
                    if (read < 0) break
                    to.write(buffer, 0, read)
                    total += read
                    copied(total)
                }
            }
        }
    }.isSuccess
    // Half a file under the right name opens and looks whole, so a failed copy goes. It was empty
    // before the write, so all that goes is what this copy put there.
    if (!written) runCatching { DocumentsContract.deleteDocument(resolver, dest) }
    return if (written) CopyResult.SAVED else CopyResult.FAILED
}

/** Whether [a] and [b] name one document, as a folder's address and the save screen's can. */
private fun sameDocument(a: Uri, b: Uri): Boolean {
    if (a == b) return true
    if (a.authority != b.authority) return false
    val ids = runCatching { DocumentsContract.getDocumentId(a) to DocumentsContract.getDocumentId(b) }.getOrNull()
    return ids != null && ids.first == ids.second
}

/**
 * Whether the file at [uri] has no bytes, by the size its provider lists or, failing that, by
 * reading it. False when neither tells, so a file of unknown length is never written over.
 */
private fun holdsNothing(resolver: ContentResolver, uri: Uri): Boolean {
    val size = runCatching {
        resolver.query(uri, arrayOf(OpenableColumns.SIZE), null, null, null)?.use { row ->
            val column = row.getColumnIndex(OpenableColumns.SIZE)
            if (column < 0 || !row.moveToFirst() || row.isNull(column)) null else row.getLong(column)
        }
    }.getOrNull()
    if (size != null) return size == 0L
    return runCatching { resolver.openInputStream(uri)?.use { it.read() == -1 } }.getOrNull() == true
}

/**
 * ACTION_CREATE_DOCUMENT with the type set per file. The stock contract fixes
 * it at construction, and the viewer does not know what it is showing until an
 * intent arrives, so the picker would otherwise have to be told that every file
 * is of unknown type and would suggest names without extensions.
 */
internal class CreateTypedDocument : ActivityResultContracts.CreateDocument("*/*") {
    var type: String = "*/*"
    override fun createIntent(context: Context, input: String): Intent =
        super.createIntent(context, input).setType(type)
}
