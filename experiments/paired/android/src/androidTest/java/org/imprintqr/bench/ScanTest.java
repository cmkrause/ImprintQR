package org.imprintqr.bench;

import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import androidx.test.platform.app.InstrumentationRegistry;
import com.google.android.gms.tasks.Tasks;
import com.google.mlkit.vision.barcode.*;
import com.google.mlkit.vision.barcode.common.Barcode;
import com.google.mlkit.vision.common.InputImage;
import java.io.*;
import java.util.List;
import java.util.concurrent.TimeUnit;
import org.junit.Test;

public class ScanTest {
    @Test public void scan() throws Exception {
        Context app = InstrumentationRegistry.getInstrumentation().getTargetContext();
        BarcodeScanner scanner = BarcodeScanning.getClient(new BarcodeScannerOptions.Builder()
                .setBarcodeFormats(Barcode.FORMAT_QR_CODE).build());
        try (BufferedReader cases = new BufferedReader(new InputStreamReader(app.getAssets().open("cases.tsv"),"UTF-8"));
             PrintWriter out = new PrintWriter(app.openFileOutput("mlkit.csv",Context.MODE_PRIVATE))) {
            out.println("file,status");
            for (String line; (line = cases.readLine()) != null;) {
                String[] pair = line.split("\t",2);
                try (InputStream stream = app.getAssets().open(pair[0])) {
                    Bitmap image = BitmapFactory.decodeStream(stream);
                    List<Barcode> hits = Tasks.await(scanner.process(InputImage.fromBitmap(image,0)),30,TimeUnit.SECONDS);
                    String status = hits.isEmpty() ? "0" :
                        hits.size()==1 && pair[1].equals(hits.get(0).getRawValue()) ? "1" : "X";
                    out.println(pair[0]+","+status);
                    image.recycle();
                }
            }
        } finally { scanner.close(); }
    }
}
