package com.iftikharviram.college;

import android.annotation.SuppressLint;
import android.app.Activity;
import android.app.DownloadManager;
import android.content.Intent;
import android.graphics.Bitmap;
import android.net.Uri;
import android.os.Bundle;
import android.os.Environment;
import android.view.View;
import android.webkit.CookieManager;
import android.webkit.URLUtil;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.EditText;
import android.widget.ProgressBar;
import android.widget.TextView;
import android.widget.Toast;

/**
 * Thin native shell around the College Management web app.
 *
 * FastAPI (backend) and Next.js (UI) run on the laptop; this activity just
 * loads the UI in a WebView and adds what a browser would otherwise give:
 *
 *  - a first-run "server" screen (USB / Wi-Fi presets), stored in prefs;
 *  - a "can't reach the server" screen with Retry / Change server;
 *  - file picking for every upload field (documents, photos, attachments);
 *  - downloads into the phone's Downloads folder;
 *  - the back button walking page history before leaving the app.
 *
 * localStorage lives inside the WebView, so the login session survives
 * app restarts. The API host is derived from the page host by the web app
 * itself (see frontend/src/lib/api.ts), so USB mode (adb reverse) and
 * Wi-Fi mode both work with no extra configuration.
 */
public class MainActivity extends Activity {
    private static final int FILE_PICK = 101;
    private static final String PREFS = "college_ms";
    private static final String KEY_URL = "server_url";
    /** Chromium's ERR_ABORTED: a download or a new navigation cancelled the
     * current one - never a real connectivity problem. */
    private static final int ERR_ABORTED = -3;

    private WebView web;
    private View setupView;
    private View errorView;
    private ProgressBar progress;
    private EditText urlInput;
    private TextView errorText;
    private String serverUrl;
    private boolean pageLoaded;
    private ValueCallback<Uri[]> filePathCallback;

    @SuppressLint("SetJavaScriptEnabled")
    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_main);

        // Wi-Fi mode dies when the screen sleeps: Android puts the radio into
        // power-save (DTIM) and stops answering TCP/ICMP from the laptop.
        // Keeping the screen on while the app is in use keeps the link alive.
        getWindow().addFlags(android.view.WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);

        web = findViewById(R.id.web);
        setupView = findViewById(R.id.setup);
        errorView = findViewById(R.id.error);
        progress = findViewById(R.id.progress);
        urlInput = findViewById(R.id.url_input);
        errorText = findViewById(R.id.error_text);

        WebSettings settings = web.getSettings();
        settings.setJavaScriptEnabled(true);
        settings.setDomStorageEnabled(true);   // localStorage holds the login tokens
        settings.setDatabaseEnabled(true);
        settings.setLoadWithOverviewMode(true);
        settings.setUseWideViewPort(true);
        settings.setSupportZoom(true);
        settings.setBuiltInZoomControls(true);
        settings.setDisplayZoomControls(false);
        settings.setAllowFileAccess(true);
        settings.setMediaPlaybackRequiresUserGesture(false);

        web.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                Uri uri = request.getUrl();
                String scheme = uri.getScheme() == null ? "" : uri.getScheme();
                if (scheme.startsWith("http")) {
                    String host = uri.getHost() == null ? "" : uri.getHost();
                    String serverHost = serverUrl == null ? null : Uri.parse(serverUrl).getHost();
                    if (serverHost != null && serverHost.equalsIgnoreCase(host)) {
                        return false;               // our own server: stay in the app
                    }
                    openExternally(uri);            // any other website: use the browser
                    return true;
                }
                openExternally(uri);                // tel:, mailto:, ...
                return true;
            }

            @Override
            public void onReceivedError(WebView view, WebResourceRequest request, WebResourceError error) {
                if (!request.isForMainFrame()) return;
                int code = error.getErrorCode();
                // A cancelled navigation while a page is already on screen
                // (download started, redirect) is not a connectivity failure.
                if (code == ERR_ABORTED && pageLoaded) return;
                showError(String.valueOf(error.getDescription()));
            }

            @Override
            public void onPageStarted(WebView view, String url, Bitmap favicon) {
                progress.setVisibility(View.VISIBLE);
                errorView.setVisibility(View.GONE);
            }

            @Override
            public void onPageFinished(WebView view, String url) {
                progress.setVisibility(View.GONE);
                pageLoaded = true;
            }
        });

        web.setWebChromeClient(new WebChromeClient() {
            @Override
            public void onProgressChanged(WebView view, int newProgress) {
                progress.setProgress(newProgress);
            }

            @Override
            public boolean onShowFileChooser(WebView view, ValueCallback<Uri[]> callback, FileChooserParams params) {
                if (filePathCallback != null) filePathCallback.onReceiveValue(null);
                filePathCallback = callback;
                Intent intent = new Intent(Intent.ACTION_GET_CONTENT);
                intent.addCategory(Intent.CATEGORY_OPENABLE);
                String type = "*/*";
                String[] accepts = params.getAcceptTypes();
                if (accepts != null && accepts.length > 0 && accepts[0] != null
                        && !accepts[0].isEmpty() && !accepts[0].startsWith(".")) {
                    type = accepts[0];
                }
                intent.setType(type);
                try {
                    startActivityForResult(intent, FILE_PICK);
                } catch (Exception e) {
                    filePathCallback = null;
                    callback.onReceiveValue(null);
                    Toast.makeText(MainActivity.this, "No file picker available", Toast.LENGTH_SHORT).show();
                }
                return true;
            }
        });

        web.setDownloadListener((url, userAgent, contentDisposition, mimeType, contentLength) -> {
            try {
                DownloadManager.Request request = new DownloadManager.Request(Uri.parse(url));
                request.setMimeType(mimeType);
                String name = URLUtil.guessFileName(url, contentDisposition, mimeType);
                request.setDestinationInExternalPublicDir(Environment.DIRECTORY_DOWNLOADS, name);
                request.setNotificationVisibility(DownloadManager.Request.VISIBILITY_VISIBLE_NOTIFY_COMPLETED);
                String cookie = CookieManager.getInstance().getCookie(url);
                if (cookie != null) request.addRequestHeader("Cookie", cookie);
                if (userAgent != null) request.addRequestHeader("User-Agent", userAgent);
                ((DownloadManager) getSystemService(DOWNLOAD_SERVICE)).enqueue(request);
                Toast.makeText(MainActivity.this, "Saving " + name, Toast.LENGTH_SHORT).show();
            } catch (Exception e) {
                Toast.makeText(MainActivity.this, "Download failed", Toast.LENGTH_SHORT).show();
            }
        });

        findViewById(R.id.btn_save).setOnClickListener(v -> saveAndLoad());
        findViewById(R.id.btn_preset_usb).setOnClickListener(v -> urlInput.setText(R.string.url_usb));
        findViewById(R.id.btn_preset_wifi).setOnClickListener(v -> urlInput.setText(R.string.url_wifi));
        findViewById(R.id.btn_retry).setOnClickListener(v -> {
            errorView.setVisibility(View.GONE);
            if (web.getUrl() == null && serverUrl != null) web.loadUrl(serverUrl);
            else web.reload();
        });
        findViewById(R.id.btn_change_server).setOnClickListener(v -> showSetup());
        findViewById(R.id.btn_settings).setOnClickListener(v -> showSetup());

        serverUrl = getSharedPreferences(PREFS, MODE_PRIVATE).getString(KEY_URL, null);
        if (serverUrl == null) showSetup();
        else load(serverUrl);
    }

    private void saveAndLoad() {
        String url = urlInput.getText().toString().trim();
        if (url.isEmpty()) {
            urlInput.setError("Enter the server address");
            return;
        }
        if (!url.startsWith("http://") && !url.startsWith("https://")) url = "http://" + url;
        getSharedPreferences(PREFS, MODE_PRIVATE).edit().putString(KEY_URL, url).apply();
        load(url);
    }

    private void load(String url) {
        serverUrl = url;
        pageLoaded = false;
        setupView.setVisibility(View.GONE);
        errorView.setVisibility(View.GONE);
        web.setVisibility(View.VISIBLE);
        web.loadUrl(url);
    }

    private void showSetup() {
        errorView.setVisibility(View.GONE);
        setupView.setVisibility(View.VISIBLE);
        urlInput.setText(serverUrl != null ? serverUrl : getString(R.string.url_wifi));
        urlInput.setSelection(urlInput.getText().length());
    }

    private void showError(String message) {
        progress.setVisibility(View.GONE);
        setupView.setVisibility(View.GONE);
        errorView.setVisibility(View.VISIBLE);
        String host = serverUrl == null ? null : Uri.parse(serverUrl).getHost();
        errorText.setText(getString(R.string.error_reach, host == null ? "" : host, message));
    }

    private void openExternally(Uri uri) {
        try {
            startActivity(new Intent(Intent.ACTION_VIEW, uri));
        } catch (Exception e) {
            Toast.makeText(this, "Nothing on this phone can open that link", Toast.LENGTH_SHORT).show();
        }
    }

    @Override
    protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        if (requestCode == FILE_PICK) {
            Uri[] results = null;
            if (resultCode == RESULT_OK && data != null) {
                if (data.getClipData() != null) {
                    int count = data.getClipData().getItemCount();
                    results = new Uri[count];
                    for (int i = 0; i < count; i++) results[i] = data.getClipData().getItemAt(i).getUri();
                } else if (data.getData() != null) {
                    results = new Uri[]{data.getData()};
                }
            }
            if (filePathCallback != null) {
                filePathCallback.onReceiveValue(results);
                filePathCallback = null;
            }
            return;
        }
        super.onActivityResult(requestCode, resultCode, data);
    }

    @Override
    public void onBackPressed() {
        boolean overlay = errorView.getVisibility() == View.VISIBLE
                || setupView.getVisibility() == View.VISIBLE;
        if (overlay) {
            if (pageLoaded) {           // back to the page still underneath
                errorView.setVisibility(View.GONE);
                setupView.setVisibility(View.GONE);
                return;
            }
            super.onBackPressed();      // nothing loaded yet: leave the app
            return;
        }
        if (web.canGoBack()) web.goBack();
        else super.onBackPressed();
    }
}
