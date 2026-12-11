package org.adafv.srne;

import android.app.Activity;
import android.os.Bundle;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;

import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;

public final class MonitorActivity extends Activity {
    private static final String FIREBASE_ORIGIN =
            "https://prueba---srne-1-default-rtdb.firebaseio.com/";
    private WebView webView;

    @Override
    public void onCreate(Bundle state) {
        super.onCreate(state);
        ConnectionJob.createChannel(this);
        ConnectionJob.schedule(this);
        webView = new WebView(this);
        webView.setBackgroundColor(0xff0b121b);
        setContentView(webView);

        WebSettings settings = webView.getSettings();
        settings.setJavaScriptEnabled(true);
        settings.setDomStorageEnabled(false);
        settings.setAllowFileAccess(false);
        settings.setAllowContentAccess(false);
        settings.setAllowFileAccessFromFileURLs(false);
        settings.setAllowUniversalAccessFromFileURLs(false);
        settings.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        webView.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView view, String url) {
                // The monitor is an embedded page, not a general-purpose browser.
                return true;
            }

            @Override
            public boolean shouldOverrideUrlLoading(
                    WebView view, android.webkit.WebResourceRequest request) {
                return true;
            }
        });

        try (InputStream stream = getAssets().open("monitor.html")) {
            ByteArrayOutputStream output = new ByteArrayOutputStream();
            byte[] buffer = new byte[8192];
            int count;
            while ((count = stream.read(buffer)) != -1) {
                output.write(buffer, 0, count);
            }
            String html = new String(output.toByteArray(), StandardCharsets.UTF_8);
            html = html.replace("</head>",
                    "<style>#open,#drop,#csv,header .sub,.source-row{display:none!important}"
                    + ".source{margin:12px 0;padding:10px 15px}"
                    + "#status{margin-top:0;min-height:0;font-size:12px}"
                    + "</style></head>");
            // HTTPS base URL enables the page's Firebase fetch without unsafe file access.
            webView.loadDataWithBaseURL(FIREBASE_ORIGIN, html, "text/html", "UTF-8",
                    FIREBASE_ORIGIN);
        } catch (Exception error) {
            webView.loadDataWithBaseURL(FIREBASE_ORIGIN,
                    "<html><body><h2>Monitor unavailable</h2>"
                    + "<p>Could not load the bundled interface.</p></body></html>",
                    "text/html", "UTF-8", FIREBASE_ORIGIN);
        }
    }

    @Override
    protected void onResume() {
        super.onResume();
        webView.onResume();
    }

    @Override
    protected void onPause() {
        // ConnectionJob keeps watching the banks while the page is hidden.
        webView.onPause();
        super.onPause();
    }

    @Override
    protected void onDestroy() {
        if (webView != null) {
            webView.destroy();
            webView = null;
        }
        super.onDestroy();
    }
}
