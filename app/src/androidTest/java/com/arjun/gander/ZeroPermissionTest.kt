package com.arjun.gander

import android.content.pm.PackageManager
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.filters.SmallTest
import androidx.test.platform.app.InstrumentationRegistry
import com.google.common.truth.Truth.assertThat
import org.junit.Test
import org.junit.runner.RunWith

/**
 * The promise, read off the package Android actually installed.
 *
 * Two things assert this, and they are deliberately not one thing.
 * app/build.gradle.kts fails the build on the merged manifest, before an APK
 * exists. This asks a real Android about a real installed package, which is
 * the only one of the two that could catch something introduced between the
 * manifest and the device.
 */
@RunWith(AndroidJUnit4::class)
@SmallTest
class ZeroPermissionTest {

    private val context = InstrumentationRegistry.getInstrumentation().targetContext

    @Test
    fun theInstalledAppHasNoInternetPermission() {
        val granted = context.checkPermission(
            android.Manifest.permission.INTERNET,
            android.os.Process.myPid(),
            android.os.Process.myUid()
        )
        assertThat(granted).isEqualTo(PackageManager.PERMISSION_DENIED)
    }

    /** Nothing outside the one self-granted signature permission. */
    @Test
    fun theOnlyPermissionIsTheSelfGrantedReceiverOne() {
        val allowed = setOf(
            "${context.packageName}.DYNAMIC_RECEIVER_NOT_EXPORTED_PERMISSION"
        )
        val info = context.packageManager.getPackageInfo(
            context.packageName, PackageManager.GET_PERMISSIONS
        )
        val unexpected = info.requestedPermissions.orEmpty().filterNot { it in allowed }
        assertThat(unexpected).isEmpty()
    }
}
