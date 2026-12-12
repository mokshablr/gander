package io.github.shashwat42.binder

import android.content.ContentResolver
import android.content.Context
import android.content.pm.ApplicationInfo
import android.content.pm.PackageInfo
import android.content.pm.ProviderInfo
import android.net.Uri
import android.provider.DocumentsContract
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import com.google.common.truth.Truth.assertThat
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.Shadows.shadowOf

/**
 * Save a copy writes only into a new, empty file. Android's save screen also lets a reader pick a
 * file that is already there, the open one included, and confirm writing over it.
 */
@RunWith(AndroidJUnit4::class)
class SaveCopyTest {

    private lateinit var resolver: ContentResolver
    private lateinit var disk: DiskDocumentsProvider
    private val pdf = Fixtures.bytes("six-pages.pdf")

    @Before
    fun setUp() {
        resolver = ApplicationProvider.getApplicationContext<android.content.Context>().contentResolver
        FixtureProvider.install()
        disk = DiskDocumentsProvider.install()
    }

    @Test
    fun theOpenFileIsRefusedAndKeepsItsBytes() {
        val open = disk.put("report.pdf", pdf)

        assertThat(writeCopy(resolver, open, open)).isEqualTo(CopyResult.TAKEN)

        assertThat(disk.bytes("report.pdf")).isEqualTo(pdf)
        assertThat(disk.deleted).isEmpty()
    }

    /** Opened from a folder added in Binder, its address is the folder's, and the save screen's is not. */
    @Test
    fun theOpenFileIsRefusedByAnyAddressEvenWhereItsSizeIsListedAsNothing() {
        disk.put("report.pdf", pdf)
        disk.listsZero = true
        val tree = DocumentsContract.buildTreeDocumentUri(DiskDocumentsProvider.AUTHORITY, "root")
        val open = DocumentsContract.buildDocumentUriUsingTree(tree, "report.pdf")

        assertThat(writeCopy(resolver, open, disk.uri("report.pdf"))).isEqualTo(CopyResult.TAKEN)

        assertThat(disk.bytes("report.pdf")).isEqualTo(pdf)
        assertThat(disk.deleted).isEmpty()
    }

    @Test
    fun anotherFileWithBytesInItIsRefused() {
        val other = disk.put("notes.pdf", byteArrayOf(1, 2, 3))

        assertThat(writeCopy(resolver, FixtureProvider.uriFor("six-pages.pdf"), other)).isEqualTo(CopyResult.TAKEN)

        assertThat(disk.bytes("notes.pdf")).isEqualTo(byteArrayOf(1, 2, 3))
        assertThat(disk.deleted).isEmpty()
    }

    @Test
    fun anotherFileWithBytesInItIsRefusedWhereItsProviderListsNoSize() {
        disk.listsSizes = false
        val other = disk.put("notes.pdf", byteArrayOf(1, 2, 3))

        assertThat(writeCopy(resolver, FixtureProvider.uriFor("six-pages.pdf"), other)).isEqualTo(CopyResult.TAKEN)

        assertThat(disk.bytes("notes.pdf")).isEqualTo(byteArrayOf(1, 2, 3))
    }

    @Test
    fun aNewEmptyDocumentGetsTheWholeFile() {
        val made = disk.put("copy.pdf")
        var copied = 0L

        assertThat(writeCopy(resolver, FixtureProvider.uriFor("six-pages.pdf"), made) { copied = it })
            .isEqualTo(CopyResult.SAVED)

        assertThat(disk.bytes("copy.pdf")).isEqualTo(pdf)
        assertThat(copied).isEqualTo(pdf.size.toLong())
    }

    @Test
    fun aNewEmptyDocumentGetsTheWholeFileWhereItsProviderListsNoSize() {
        disk.listsSizes = false
        val made = disk.put("copy.pdf")

        assertThat(writeCopy(resolver, FixtureProvider.uriFor("six-pages.pdf"), made)).isEqualTo(CopyResult.SAVED)

        assertThat(disk.bytes("copy.pdf")).isEqualTo(pdf)
    }

    @Test
    fun aFailedCopyDeletesOnlyTheEmptyDocumentItWasWriting() {
        disk.put("notes.pdf", byteArrayOf(1, 2, 3))
        val made = disk.put("copy.pdf")

        assertThat(writeCopy(resolver, FixtureProvider.uriFor(FixtureProvider.BROKEN), made)).isEqualTo(CopyResult.FAILED)

        assertThat(disk.deleted).containsExactly("copy.pdf")
        assertThat(disk.bytes("notes.pdf")).isEqualTo(byteArrayOf(1, 2, 3))
    }

    @Test
    fun theMessageNamesTheFolderAsTheSaveScreenShowedIt() {
        val context = ApplicationProvider.getApplicationContext<Context>()
        fun said(address: String) = savedMessage(context, Uri.parse(address))
        val storage = "content://com.android.externalstorage.documents/document/"
        assertThat(said("${storage}primary%3ADownload%2FNotes.pdf")).isEqualTo("Copy saved in Download")
        assertThat(said("${storage}primary%3ADocuments%2FWork%2FNotes.pdf")).isEqualTo("Copy saved in Work")
        assertThat(said("${storage}1A2B-3C4D%3AScans%2FNotes.pdf")).isEqualTo("Copy saved in Scans")
        // At a storage's top the save screen names the phone, which Binder can't read
        assertThat(said("${storage}primary%3ANotes.pdf")).isEqualTo("Copy saved")
        val downloads = "content://com.android.providers.downloads.documents/document/"
        assertThat(said("${downloads}raw%3A%2Fstorage%2Femulated%2F0%2FDownload%2FBills%2FNotes.pdf")).isEqualTo("Copy saved in Bills")
        assertThat(said("${downloads}msf%3A1000000042")).isEqualTo("Copy saved in Downloads")
        assertThat(said("${downloads}42")).isEqualTo("Copy saved in Downloads")
        assertThat(said("content://com.android.providers.media.documents/document/document%3A42")).isEqualTo("Copy saved")
        // Another app's place, by that app's name
        val drive = ApplicationInfo().apply {
            packageName = "com.google.android.apps.docs"
            nonLocalizedLabel = "Drive"
        }
        shadowOf(context.packageManager).installPackage(
            PackageInfo().apply {
                packageName = drive.packageName
                applicationInfo = drive
                providers = arrayOf(
                    ProviderInfo().apply {
                        authority = "com.google.android.apps.docs.storage"
                        packageName = drive.packageName
                        name = "com.google.android.apps.docs.Storage"
                        applicationInfo = drive
                    }
                )
            }
        )
        assertThat(said("content://com.google.android.apps.docs.storage/document/acc%3D1%3Bdoc%3Dencoded%3Dabc"))
            .isEqualTo("Copy saved in Drive")
        // Nothing to read: an app nobody has, Binder's own place, or an address that isn't a document's
        assertThat(said("content://com.example.gone/document/a%2Fb.pdf")).isEqualTo("Copy saved")
        assertThat(said(disk.uri("copy.pdf").toString())).isEqualTo("Copy saved")
        assertThat(said("content://io.github.shashwat42.binder.fileprovider/cache/out.pdf")).isEqualTo("Copy saved")
    }
}
