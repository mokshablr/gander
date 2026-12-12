package io.github.shashwat42.binder

import android.net.Uri
import androidx.test.ext.junit.runners.AndroidJUnit4
import com.google.common.truth.Truth.assertThat
import org.junit.Test
import org.junit.runner.RunWith

/** Which tapped links are offered to the reader, issue #91. */
@RunWith(AndroidJUnit4::class)
class LinkOfferTest {

    private fun offered(url: String, mainFrame: Boolean = true, gesture: Boolean = true): String? =
        addressToOffer(Uri.parse(url), mainFrame, gesture)?.toString()

    @Test
    fun aWebsiteAnEmailAddressAndAPhoneNumberAreOffered() {
        listOf(
            "https://example.com/ferry?day=1#winter",
            "http://example.com/",
            "HTTPS://example.com/",
            "mailto:keeper@example.com",
            "tel:+15550100",
        ).forEach { url -> assertThat(offered(url)).isEqualTo(url) }
    }

    @Test
    fun anythingElseIsNot() {
        listOf(
            "intent://example.com#Intent;scheme=https;end",
            "file:///sdcard/Download/a.pdf",
            "content://io.github.shashwat42.binder.debug.fileprovider/cache/x",
            "javascript:alert(1)",
            "ftp://example.com/file",
            "market://details?id=com.example",
            "https:///no-host",
            "mailto:",
            "tel:",
            // Binder's own host: its pages open in the viewer, and nothing else there is a website
            "https://appassets.androidplatform.net/doc/file.pdf",
        ).forEach { url -> assertThat("$url ${offered(url)}").isEqualTo("$url null") }
    }

    /** Only a tap, and only in the page itself: never something the page did on its own. */
    @Test
    fun onlyATapOnThePageItself() {
        assertThat(offered("https://example.com/", gesture = false)).isNull()
        assertThat(offered("https://example.com/", mainFrame = false)).isNull()
    }
}
