package com.arjun.gander

import android.app.Activity
import android.app.ActivityManager
import android.app.ActivityManager.AppTask
import android.app.ActivityManager.TaskDescription
import android.content.ComponentName
import android.content.Context
import android.content.Intent
import android.net.Uri
import android.os.Bundle
import android.view.View
import android.view.ViewGroup
import android.widget.TextView
import androidx.core.view.children
import androidx.recyclerview.widget.RecyclerView
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import com.google.android.material.appbar.MaterialToolbar
import com.google.common.truth.Truth.assertThat
import java.util.concurrent.Executor
import org.junit.Before
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.Shadows.shadowOf
import org.robolectric.android.controller.ActivityController
import org.robolectric.shadow.api.Shadow
import org.robolectric.shadows.ShadowAppTask

/**
 * Several files open at once, issue #110: which files count, what the list under the name offers,
 * and where Back and the crosses go. Robolectric keeps no tasks, and numbers every activity's 0, so
 * each test says which tasks there are. What Android does with them was checked on emulators.
 */
@RunWith(AndroidJUnit4::class)
class OpenFilesTest {

    @get:Rule val closing = ClosesActivities()

    private lateinit var context: Context

    @Before
    fun setUp() {
        context = ApplicationProvider.getApplicationContext()
        FixtureProvider.install()
        Thumbs.resetForTests()
    }

    /** A task of Gander's begun with [base], named after the file [name] where that is one of several. */
    private fun task(id: Int, base: String, name: String? = null, activities: Int = 1): AppTask {
        val info = ActivityManager.RecentTaskInfo()
        @Suppress("DEPRECATION")
        info.persistentId = id
        info.baseIntent = Intent().setComponent(ComponentName(context, base))
        info.topActivity = ComponentName(context, ViewerActivity.INTERNAL_VIEWER)
        info.numActivities = activities
        @Suppress("DEPRECATION")
        info.taskDescription = TaskDescription(name)
        return ShadowAppTask.newInstance().also { it.shadow().setTaskInfo(info) }
    }

    private fun AppTask.shadow() = Shadow.extract<ShadowAppTask>(this)

    private fun tasksAre(vararg tasks: AppTask) =
        shadowOf(context.getSystemService(ActivityManager::class.java)).setAppTasks(tasks.toList())

    private fun recent(fixture: String): Uri = FixtureProvider.uriFor(fixture).also {
        context.contentResolver.takePersistableUriPermission(it, Intent.FLAG_GRANT_READ_URI_PERMISSION)
        Recents.add(context, it, fixture)
    }

    private fun opened(fixture: String, state: Bundle? = null): ActivityController<InternalViewer> {
        val intent = Intent(context, InternalViewer::class.java).setData(FixtureProvider.uriFor(fixture))
        val controller = closing.build(InternalViewer::class.java, intent)
        controller.get().documentLoader = Executor { it.run() }
        controller.create(state)
        if (!controller.get().isFinishing) controller.start().resume().visible()
        settle()
        return controller
    }

    private val Activity.nameView: TextView
        get() = findViewById<MaterialToolbar>(R.id.toolbar).let { bar ->
            bar.children.filterIsInstance<TextView>().first { it.text == bar.title }
        }

    private val ViewerActivity.list: View get() = openFiles.popup!!.contentView

    private fun View.all(): Sequence<View> =
        sequenceOf(this) + ((this as? ViewGroup)?.children?.flatMap { it.all() } ?: emptySequence())

    private fun View.names() = all().filter { it.id == R.id.title }.map { (it as TextView).text.toString() }.toList()

    private fun View.said(words: String) = all().first { it.contentDescription == words }

    @Test
    fun aFileOpenedFromTheListStaysInGandersTask() {
        recent("plain.txt")
        val home = closing.build(MainActivity::class.java)
        home.setup()
        shadowOf(home.get().mainLooper).idle()
        settleRows(home.get())

        val row = home.get().findViewById<RecyclerView>(R.id.list).all().first {
            it.contentDescription?.startsWith("plain.txt") == true
        }
        row.performClick()

        val started = shadowOf(home.get()).nextStartedActivity
        assertThat(started.component?.className).isEqualTo(ViewerActivity.INTERNAL_VIEWER)
        assertThat(started.flags and (Intent.FLAG_ACTIVITY_NEW_DOCUMENT or Intent.FLAG_ACTIVITY_NEW_TASK)).isEqualTo(0)
    }

    @Test
    fun aFilePickedToOpenBesideAnotherGetsATaskOfItsOwn() {
        val uri = recent("plain.txt")
        val picker = closing.build(FilePicker::class.java)
        picker.setup()
        settleRows(picker.get())

        picker.get().findViewById<RecyclerView>(R.id.list).all().first {
            it.contentDescription?.startsWith("plain.txt") == true
        }.performClick()

        val started = shadowOf(picker.get()).nextStartedActivity
        assertThat(started.data).isEqualTo(uri)
        assertThat(started.flags and Intent.FLAG_ACTIVITY_NEW_DOCUMENT).isNotEqualTo(0)
        assertThat(started.flags and Intent.FLAG_ACTIVITY_MULTIPLE_TASK).isNotEqualTo(0)
        assertThat(picker.get().isFinishing).isTrue()
    }

    /** The rows are read on a thread of the list's own. */
    private fun settleRows(home: MainActivity) {
        home.loader.submit {}.get()
        settle()
        home.findViewById<RecyclerView>(R.id.list).apply {
            measure(
                View.MeasureSpec.makeMeasureSpec(1080, View.MeasureSpec.EXACTLY),
                View.MeasureSpec.makeMeasureSpec(1920, View.MeasureSpec.EXACTLY)
            )
            layout(0, 0, 1080, 1920)
        }
    }

    @Test
    fun aFileAloneOffersTheRecentOnesAndNothingToClose() {
        recent("notes.md")
        recent("plain.txt")
        tasksAre(task(0, MainActivity::class.java.name, activities = 2))
        val viewer = opened("plain.txt").get()
        assertThat(viewer.nameView.contentDescription).isEqualTo("plain.txt, open another file")

        viewer.nameView.performClick()

        assertThat(viewer.list.names()).containsExactly("notes.md")
        assertThat(viewer.list.findViewById<View>(R.id.closeAll).visibility).isEqualTo(View.GONE)
        assertThat(OpenFiles.joined(viewer)).isFalse()
    }

    @Test
    fun severalFilesAreListedOldestFirstAndACrossClosesOne() {
        val other = task(4, ViewerActivity.INTERNAL_VIEWER, "budget.xlsx")
        tasksAre(other, task(0, ViewerActivity.INTERNAL_VIEWER, "plain.txt"), task(7, ViewerActivity.INTERNAL_VIEWER, "deck.pptx"))
        val viewer = opened("plain.txt").get()
        assertThat(viewer.nameView.contentDescription).isEqualTo("plain.txt, 3 files open")

        viewer.openFiles.open()
        assertThat(viewer.list.names().take(3)).containsExactly("plain.txt", "budget.xlsx", "deck.pptx").inOrder()
        assertThat(viewer.list.said("plain.txt, TXT").isSelected).isTrue()
        viewer.list.said("Close budget.xlsx").performClick()

        assertThat(other.shadow().isFinishedAndRemoved()).isTrue()
        // Android goes on listing the task for a moment, and the list has let go of it already
        assertThat(viewer.list.names().take(2)).containsExactly("plain.txt", "deck.pptx").inOrder()
        assertThat(viewer.isFinishing).isFalse()
    }

    @Test
    fun backGoesToTheOpenFileLookedAtBefore() {
        tasksAre(
            task(0, ViewerActivity.INTERNAL_VIEWER, "plain.txt"),
            task(7, ViewerActivity.INTERNAL_VIEWER, "deck.pptx"), task(4, ViewerActivity.INTERNAL_VIEWER, "budget.xlsx")
        )
        val viewer = opened("plain.txt").get()

        viewer.onBackPressedDispatcher.onBackPressed()

        val started = shadowOf(viewer).nextStartedActivity
        assertThat(started.flags and Intent.FLAG_ACTIVITY_SINGLE_TOP).isNotEqualTo(0)
        // Told no file: the viewer there keeps the one it has
        assertThat(started.data).isNull()
        assertThat(viewer.isFinishing).isTrue()
    }

    /** Only once a second is asked for from it, where one opened from Gander's list joins the others itself. */
    @Test
    fun aFileFromAnotherAppDoesNotJoinTheOthers() {
        val other = task(4, ViewerActivity.INTERNAL_VIEWER, "budget.xlsx")
        tasksAre(task(0, ViewerActivity::class.java.name), other)
        assertThat(OpenFiles.joined(opened("plain.txt").get())).isFalse()

        tasksAre(task(0, MainActivity::class.java.name, activities = 2), other)
        assertThat(OpenFiles.joined(opened("plain.txt").get())).isTrue()
    }

    @Test
    fun aFileClosedWhileAndroidHadDroppedItDoesNotComeBack() {
        tasksAre(task(0, MainActivity::class.java.name, "plain.txt", activities = 2), task(4, ViewerActivity.INTERNAL_VIEWER, "budget.xlsx"))
        val viewer = opened("plain.txt").get()
        val state = Bundle().also { OpenFiles.save(viewer, it) }

        OpenFiles.close(viewer, OpenFiles.all(viewer).first())

        assertThat(opened("plain.txt", state).get().isFinishing).isTrue()
        // The next file opened there is another matter
        assertThat(opened("plain.txt").get().isFinishing).isFalse()
    }
}
