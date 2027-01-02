package com.arjun.gander

import android.app.Activity
import android.app.ActivityManager
import android.app.ActivityManager.TaskDescription
import android.content.Context
import android.content.Intent
import android.net.Uri
import android.os.Bundle
import android.provider.DocumentsContract
import androidx.core.content.edit
import java.util.UUID

/**
 * The files open together, issue #110.
 *
 * A file opens as it always has, in Gander's own task or, from another app, in one of its own. One
 * opened beside it, from the list under its name, gets a task of its own, which is what keeps each
 * file as it was left while another is on screen.
 *
 * Android's list of Gander's tasks is the list of open files, so it still holds the ones whose viewer
 * Android has dropped to save memory. A file belongs to it once its viewer has named its task after
 * it, which a file alone never does, so its card in recent apps stays as it was. Android forgets the
 * name with the viewer that gave it.
 */
internal object OpenFiles {

    class OpenFile(
        val task: ActivityManager.AppTask,
        val id: Int,
        val name: String,
        /** The folder it was opened from, where that is known. */
        val folder: String?,
    )

    /** A viewer that is loaded, and the file it shows, which a swipe through photos changes. */
    private class Viewer(val activity: Activity, var joined: Boolean) {
        var uri: Uri? = null
        var name = ""
        var folder: String? = null
    }

    /** The one last on screen comes last. */
    private val viewers = mutableListOf<Viewer>()

    /** The lists open over a viewer to pick another file from. */
    private val pickers = mutableListOf<Activity>()

    /** The task to open the list of files in as it comes to the front, one there having been closed from it. */
    private var listWanted: Int? = null

    private val VIEWERS = setOf(ViewerActivity.INTERNAL_VIEWER, ViewerActivity::class.java.name)

    /** Oldest first, which is the order they stay in whichever was looked at last. */
    fun all(context: Context): List<OpenFile> = lastSeenFirst(context).sortedBy { it.id }

    private fun lastSeenFirst(context: Context): List<OpenFile> {
        val notes = notes(context)
        return tasks(context).mapNotNull { (task, info) ->
            @Suppress("DEPRECATION")
            val name = info.taskDescription?.label ?: return@mapNotNull null
            val id = idOf(info)
            if (notes.getString("$id", null) == CLOSED) return@mapNotNull null
            OpenFile(task, id, name, viewers.lastOrNull { it.activity.taskId == id }?.folder)
        }
    }

    private fun tasks(context: Context) =
        context.getSystemService(ActivityManager::class.java).appTasks.mapNotNull { task ->
            // Throws for a task that has gone since it was listed
            runCatching { task to task.taskInfo }.getOrNull()
        }

    @Suppress("DEPRECATION")
    private fun idOf(info: ActivityManager.RecentTaskInfo) = info.persistentId

    /** The activity the task of [activity] was started with, which stays its base after that one has gone. */
    private fun baseOf(activity: Activity): String? =
        tasks(activity).firstOrNull { (_, info) -> idOf(info) == activity.taskId }
            ?.second?.baseIntent?.component?.className

    private fun others(activity: Activity) = lastSeenFirst(activity).filter { it.id != activity.taskId }

    // ---------------------------------------------------------------
    // What a viewer says of itself
    // ---------------------------------------------------------------

    /** Counts [activity] in, unless its file was closed while Android had dropped it, when it is to finish. */
    fun created(activity: Activity, state: Bundle?): Boolean {
        val notes = notes(activity)
        if (state == null) {
            notes.edit { remove("${activity.taskId}") }
        } else if (notes.getString("${activity.taskId}", null) == CLOSED) {
            return false
        }
        viewers += Viewer(activity, state?.getBoolean(STATE_JOINED) == true)
        return true
    }

    fun save(activity: Activity, state: Bundle) = state.putBoolean(STATE_JOINED, of(activity)?.joined == true)

    fun shows(activity: Activity, uri: Uri, name: String) {
        val viewer = of(activity) ?: return
        viewer.uri = uri
        viewer.name = name
        viewer.folder = folderName(activity, uri)
        if (viewer.joined) say(viewer)
    }

    /**
     * [activity] is on screen. A file opened from Gander's own list belongs with any others already
     * open, and one from another app only once the reader has asked for a second from it. A file left
     * alone stops being one of several.
     */
    fun shown(activity: Activity) {
        val viewer = of(activity) ?: return
        viewers -= viewer
        viewers += viewer
        val base = baseOf(activity)
        val joined = when (base) {
            ViewerActivity.INTERNAL_VIEWER -> true
            MainActivity::class.java.name -> others(activity).isNotEmpty()
            else -> viewer.joined && others(activity).isNotEmpty()
        }
        if (joined == viewer.joined) return
        viewer.joined = joined
        say(viewer)
    }

    fun gone(activity: Activity) {
        viewers.removeAll { it.activity === activity }
        pickers -= activity
    }

    fun picking(activity: Activity) {
        pickers += activity
    }

    /** Whether Back from [activity] goes to another open file, or to Gander's list from a file with its own task. */
    fun joined(activity: Activity) = of(activity)?.joined == true

    /** The file the reader is adding another to. Its viewers under it, the zip it is in say, come with it. */
    fun join(activity: Activity) {
        viewers.filter { it.activity.taskId == activity.taskId && !it.joined }.forEach {
            it.joined = true
            say(it)
        }
    }

    /** Whether the list of files is to be opened over [activity], once. */
    fun listWanted(activity: Activity): Boolean =
        (listWanted == activity.taskId).also { if (it) listWanted = null }

    private fun of(activity: Activity) = viewers.firstOrNull { it.activity === activity }

    /** Names the viewer's task after its file, or gives the name up once it is no longer one of several. */
    private fun say(viewer: Viewer) {
        val named = viewer.joined && viewer.name.isNotEmpty()
        @Suppress("DEPRECATION")
        viewer.activity.setTaskDescription(if (named) TaskDescription(viewer.name) else TaskDescription())
        val uri = viewer.uri
        val key = "${viewer.activity.taskId}"
        notes(viewer.activity).edit { if (named && uri != null) putString(key, digest(uri)) else remove(key) }
    }

    // ---------------------------------------------------------------
    // Going between them
    // ---------------------------------------------------------------

    /** Goes to [uri] if it is open. */
    fun goTo(activity: Activity, uri: Uri): Boolean {
        val open = all(activity).firstOrNull { shows(it, uri, activity) } ?: return false
        if (open.id != activity.taskId) bringForward(activity, open)
        return true
    }

    /** Whether [uri] is the file on screen in the task of [activity], or one of the others open. */
    fun isOpen(activity: Activity, uri: Uri, among: List<OpenFile> = all(activity)): Boolean =
        viewers.lastOrNull { it.activity.taskId == activity.taskId }?.uri == uri ||
            among.any { shows(it, uri, activity) }

    private fun shows(file: OpenFile, uri: Uri, context: Context): Boolean {
        val viewer = viewers.lastOrNull { it.activity.taskId == file.id }
        return if (viewer != null) viewer.uri == uri else notes(context).getString("${file.id}", null) == digest(uri)
    }

    /** Opens [uri] beside the file in the task of [activity], or goes to it if it is open already. */
    fun open(activity: Activity, uri: Uri, folder: String?, place: Bundle?) {
        join(activity)
        if (goTo(activity, uri)) return
        activity.startActivity(
            Intent()
                .setClassName(activity, ViewerActivity.INTERNAL_VIEWER)
                .setData(uri)
                .putExtra(ViewerActivity.EXTRA_FOLDER, folder)
                .putExtra(MainActivity.EXTRA_PLACE, place)
                .putExtra(EXTRA_FROM_LIST, fromList(activity, baseOf(activity)))
                // A new task even where one was begun with this file, which Next file may have moved on
                .addFlags(
                    Intent.FLAG_GRANT_READ_URI_PERMISSION or
                        Intent.FLAG_ACTIVITY_NEW_DOCUMENT or Intent.FLAG_ACTIVITY_MULTIPLE_TASK
                )
        )
    }

    /** Hands on what the viewer [from] knows of where it was opened to [to], another in its task. */
    fun carry(from: Activity, to: Intent): Intent = to
        .putExtra(MainActivity.EXTRA_PLACE, from.intent.getBundleExtra(MainActivity.EXTRA_PLACE))
        .putExtra(EXTRA_FROM_LIST, from.intent.getBooleanExtra(EXTRA_FROM_LIST, false))

    /**
     * Whether the files open with [activity] began at Gander's list, where Back from the last of them
     * goes then. Those that began with a file from another app leave Back to Android.
     */
    private fun fromList(activity: Activity, base: String?): Boolean = when (base) {
        MainActivity::class.java.name -> true
        ViewerActivity.INTERNAL_VIEWER -> activity.intent.getBooleanExtra(EXTRA_FROM_LIST, false)
        else -> false
    }

    /** Gander's list over [activity], in the folder its file was opened from, to pick another. */
    fun browse(activity: Activity) {
        join(activity)
        activity.startActivity(carry(activity, Intent(activity, FilePicker::class.java)))
    }

    /**
     * Shows [file]'s viewer as it was left, with no slide: moveToFront would have Android slide the
     * whole screen, title bar and all, and takes no flag to say otherwise. Started at the top of its
     * own task, the viewer there is the one brought up, and nothing is made again. It is told no
     * file, as the one it was opened with came with a grant Gander may not hand on.
     */
    fun bringForward(activity: Activity, file: OpenFile) {
        val top = runCatching { file.task.taskInfo.topActivity }.getOrNull()
        // Something else over the viewer, the picker for Save a copy say
        if (top?.className !in VIEWERS) return file.task.moveToFront()
        val again = Intent().setComponent(top)
            .addFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP or Intent.FLAG_ACTIVITY_NO_ANIMATION)
        file.task.startActivity(activity, again, null)
    }

    // ---------------------------------------------------------------
    // Closing them
    // ---------------------------------------------------------------

    /**
     * Back, or the arrow, from [activity]: to what is under it in its task, a zip's list say, or else
     * to the open file looked at before it. The last of them goes to Gander's list, if they began there.
     */
    fun leave(activity: Activity) {
        if (!joined(activity)) return activity.finish()
        val info = tasks(activity).firstOrNull { (_, info) -> idOf(info) == activity.taskId }?.second
        val base = info?.baseIntent?.component?.className
        val inTask = (info?.numActivities ?: 1) - if (base == MainActivity::class.java.name) 1 else 0
        if (inTask > 1) return activity.finish()
        val next = others(activity).firstOrNull()
        if (next != null) bringForward(activity, next) else if (ownTask(activity, base)) goToList(activity)
        activity.finish()
    }

    /** Closes [file] from the list over [activity]. The next in the list takes its place if it was the one on screen. */
    fun close(activity: Activity, file: OpenFile) {
        if (file.id == activity.taskId) {
            val files = all(activity)
            val at = files.indexOfFirst { it.id == file.id }
            (files.getOrNull(at + 1) ?: files.getOrNull(at - 1))?.let {
                if (files.size > 2) listWanted = it.id
                bringForward(activity, it)
            }
        }
        closeTask(activity, file)
    }

    fun closeAll(activity: Activity) {
        val (here, rest) = all(activity).partition { it.id == activity.taskId }
        rest.forEach { closeTask(activity, it) }
        if (ownTask(activity, baseOf(activity))) goToList(activity)
        here.forEach { closeTask(activity, it) }
    }

    private fun closeTask(context: Context, file: OpenFile) {
        // Android goes on listing a task for a moment after its last activity finishes. And where it
        // has dropped the viewer over Gander's list, nothing can finish that but the viewer itself,
        // when it is next made: see created().
        notes(context).edit { putString("${file.id}", CLOSED) }
        (viewers.map { it.activity } + pickers).filter { it.taskId == file.id }.forEach { it.finish() }
        val base = runCatching { file.task.taskInfo.baseIntent.component?.className }.getOrNull()
        if (base in VIEWERS) runCatching { file.task.finishAndRemoveTask() }
    }

    /** Whether [activity] is in a task of its own and Gander's list, where it began, is in another. */
    private fun ownTask(activity: Activity, base: String?) =
        base == ViewerActivity.INTERNAL_VIEWER && fromList(activity, base)

    private fun goToList(activity: Activity) {
        tasks(activity).firstOrNull { (_, info) -> info.baseIntent.component?.className == MainActivity::class.java.name }
            ?.first?.moveToFront()
    }

    // ---------------------------------------------------------------

    /**
     * What is known of each task by its number: that its file was closed, or a digest of the file's
     * address, to know it again by after Android has ended Gander. Only a digest, as the names of
     * files from other apps and inside zips are not kept on the phone.
     */
    private fun notes(context: Context) = context.getSharedPreferences("open_files", Context.MODE_PRIVATE)

    /** Drops what was kept of tasks that have gone. */
    fun tidy(context: Context) {
        val here = tasks(context).map { (_, info) -> "${idOf(info)}" }
        val notes = notes(context)
        val old = notes.all.keys - here.toSet()
        if (old.isNotEmpty()) notes.edit { old.forEach(::remove) }
    }

    private fun digest(uri: Uri) = UUID.nameUUIDFromBytes(uri.toString().toByteArray()).toString()

    private fun folderName(activity: Activity, uri: Uri): String? =
        activity.intent.getBundleExtra(MainActivity.EXTRA_PLACE)
            ?.getStringArrayList(MainActivity.STATE_LABELS)?.lastOrNull()
            ?: runCatching { parentDocId(DocumentsContract.getDocumentId(uri)) }.getOrNull()
                ?.substringAfter(':')?.substringAfterLast('/')?.ifEmpty { null }

    private const val CLOSED = "closed"
    private const val EXTRA_FROM_LIST = "from_list"
    private const val STATE_JOINED = "joined"
}
