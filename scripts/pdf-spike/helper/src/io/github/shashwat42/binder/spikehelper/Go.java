package io.github.shashwat42.binder.spikehelper;

import android.app.Activity;
import android.content.Intent;
import android.net.Uri;
import android.os.Bundle;
import android.util.Log;
import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.io.OutputStream;

/**
 * Copies its PDF into its own files and hands it to Binder's PdfSpikeActivity with a one-off
 * read grant, as a chat or mail app shares an attachment.
 *
 *   adb shell am start -n io.github.shashwat42.binder.spikehelper/.Go [--es target io.github.shashwat42.binder.debug]
 */
public class Go extends Activity {
    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        try {
            File dir = new File(getFilesDir(), "shared");
            dir.mkdirs();
            File file = new File(dir, "helper-spike.pdf");
            try (InputStream in = getAssets().open("spike.pdf");
                 OutputStream out = new FileOutputStream(file)) {
                byte[] buffer = new byte[65536];
                for (int n; (n = in.read(buffer)) > 0; ) out.write(buffer, 0, n);
            }
            String target = getIntent().getStringExtra("target");
            if (target == null) target = "io.github.shashwat42.binder.debug";
            Intent view = new Intent("io.github.shashwat42.binder.PDF_SPIKE")
                    .setDataAndType(Uri.parse("content://io.github.shashwat42.binder.spikehelper.files/helper-spike.pdf"),
                            "application/pdf")
                    .setClassName(target, "io.github.shashwat42.binder.PdfSpikeActivity")
                    .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
            startActivity(view);
            Log.i("PdfSpikeHelper", "sent " + file.length() + " bytes to " + target);
        } catch (Exception e) {
            Log.e("PdfSpikeHelper", "could not send", e);
        }
        finish();
    }
}
