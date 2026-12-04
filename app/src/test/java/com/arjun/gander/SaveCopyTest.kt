package com.arjun.gander

import android.content.ContentResolver
import android.provider.DocumentsContract
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import com.google.common.truth.Truth.assertThat
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith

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

    /** Opened from a folder added in Gander, its address is the folder's, and the save screen's is not. */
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
}
