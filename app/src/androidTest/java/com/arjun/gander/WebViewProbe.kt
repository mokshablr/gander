package com.arjun.gander

import android.os.SystemClock
import android.webkit.WebView
import android.widget.FrameLayout
import androidx.test.core.app.ActivityScenario
import java.util.concurrent.CountDownLatch
import java.util.concurrent.TimeUnit

/**
 * Reads a viewer page by running JavaScript in the WebView showing it.
 *
 * Espresso-Web is the obvious tool and works for every other page, but its
 * bridge returns nothing at all against pdf.html, the only page loaded as an
 * ES module, so this asks the WebView directly.
 */
object WebViewProbe {

    private fun webViewIn(activity: ViewerActivity): WebView? {
        val container = activity.findViewById<FrameLayout>(R.id.container)
        return (0 until container.childCount)
            .map { container.getChildAt(it) }
            .filterIsInstance<WebView>()
            .firstOrNull()
    }

    /** Evaluates [js] and answers the JSON it produced, or null. */
    fun eval(scenario: ActivityScenario<ViewerActivity>, js: String): String? {
        var answer: String? = null
        val done = CountDownLatch(1)
        scenario.onActivity { activity ->
            val web = webViewIn(activity)
            if (web == null) {
                done.countDown()
            } else {
                web.evaluateJavascript(js) { value ->
                    answer = value
                    done.countDown()
                }
            }
        }
        done.await(15, TimeUnit.SECONDS)
        return answer
    }

    /** The string [js] evaluates to, with the JSON quoting taken off. */
    fun text(scenario: ActivityScenario<ViewerActivity>, js: String): String =
        eval(scenario, js).orEmpty()
            .removeSurrounding("\"")
            .replace("\\n", "\n")
            .replace("\\\"", "\"")
            .replace("\\\\", "\\")
            .let { unescapeUnicode(it) }

    /** WebView returns non-ASCII as \\uXXXX inside its JSON string. */
    private fun unescapeUnicode(s: String): String =
        Regex("""\\u([0-9a-fA-F]{4})""").replace(s) {
            it.groupValues[1].toInt(16).toChar().toString()
        }

    /**
     * Waits for [condition] to hold, polling. Documents take seconds to open
     * on an emulator and there is no event to wait on from out here.
     */
    fun await(
        scenario: ActivityScenario<ViewerActivity>,
        condition: String,
        what: String,
        timeoutMs: Long = 60_000
    ) {
        val deadline = System.currentTimeMillis() + timeoutMs
        var last: String? = null
        while (System.currentTimeMillis() < deadline) {
            last = eval(scenario, "(function () { try { return ($condition) ? 1 : 0; }" +
                " catch (e) { return 'threw: ' + e; } })()")
            if (last == "1") return
            Thread.sleep(250)
        }
        throw AssertionError("Timed out waiting for $what. Last answer: $last")
    }
}

/** What [probe] answers once it has something to, asked again until then. */
fun <T : Any> waitFor(what: String, probe: () -> T?): T {
    val deadline = SystemClock.uptimeMillis() + 15_000
    while (true) {
        probe()?.let { return it }
        check(SystemClock.uptimeMillis() < deadline) { "timed out waiting for $what" }
        Thread.sleep(50)
    }
}

/** Waits for the page to say the PDF needs a password, which keeps Print from sending it. */
fun awaitPrintLocked(scenario: ActivityScenario<ViewerActivity>) {
    val deadline = System.currentTimeMillis() + 30_000
    while (System.currentTimeMillis() < deadline) {
        var locked = false
        scenario.onActivity { locked = it.printLocked }
        if (locked) return
        Thread.sleep(250)
    }
    throw AssertionError("The viewer never heard the PDF needs a password, so Print would send it")
}
