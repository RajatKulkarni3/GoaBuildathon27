package com.rajatkulkarni.apkriskanalyser;

import android.content.Intent;
import android.database.Cursor;
import android.net.Uri;
import android.os.Bundle;
import android.provider.OpenableColumns;
import android.webkit.JavascriptInterface;
import androidx.activity.EdgeToEdge;
import com.getcapacitor.BridgeActivity;
import java.io.BufferedReader;
import java.io.DataOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.UUID;
import org.json.JSONObject;

/**
 * MainActivity handling optional share-to-scan ACTION_SEND intents safely.
 *
 * Security guarantees:
 * - Never executes, installs, or opens any shared APK.
 * - Never trusts display filenames (strips path separators and caps length).
 * - Enforces MAX_UPLOAD_BYTES (100 MB) while streaming content:// URI to private app cache.
 * - Streams uploads directly from disk to avoid WebView/base64 OOM crashes.
 * - Always deletes cached APK copies on completion, failure, cancel, or app startup cleanup.
 */
public class MainActivity extends BridgeActivity {
    private static final long MAX_UPLOAD_BYTES = 100L * 1024L * 1024L;
    private File pendingApkFile = null;
    private String pendingDisplayName = "shared.apk";
    private long pendingSizeBytes = 0L;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        EdgeToEdge.enable(this);
        cleanupOrphanedCache();
        if (getBridge() != null && getBridge().getWebView() != null) {
            getBridge().getWebView().addJavascriptInterface(new VigilShareBridge(), "VigilShare");
        }
        handleIncomingIntent(getIntent());
    }

    @Override
    protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        setIntent(intent);
        handleIncomingIntent(intent);
    }

    private void cleanupOrphanedCache() {
        File[] files = getCacheDir().listFiles();
        if (files == null) return;
        for (File f : files) {
            if (f.getName().startsWith("vigil-share-") && f.getName().endsWith(".apk")) {
                //noinspection ResultOfMethodCallIgnored
                f.delete();
            }
        }
    }

    private synchronized void clearPendingLocked() {
        if (pendingApkFile != null && pendingApkFile.exists()) {
            //noinspection ResultOfMethodCallIgnored
            pendingApkFile.delete();
        }
        pendingApkFile = null;
        pendingDisplayName = "shared.apk";
        pendingSizeBytes = 0L;
    }

    private String sanitizeDisplayName(String raw) {
        if (raw == null || raw.trim().isEmpty()) return "shared.apk";
        String base = raw.replace("\\", "/");
        int slash = base.lastIndexOf('/');
        if (slash >= 0) base = base.substring(slash + 1);
        base = base.replaceAll("[^a-zA-Z0-9._ -]", "_").trim();
        if (base.isEmpty()) return "shared.apk";
        if (base.length() > 100) base = base.substring(base.length() - 100);
        return base;
    }

    private String queryDisplayName(Uri uri) {
        try (Cursor c = getContentResolver().query(uri, null, null, null, null)) {
            if (c != null && c.moveToFirst()) {
                int idx = c.getColumnIndex(OpenableColumns.DISPLAY_NAME);
                if (idx >= 0) return sanitizeDisplayName(c.getString(idx));
            }
        } catch (Exception ignored) {
            // Fall back to safe generic name
        }
        return "shared.apk";
    }

    private void handleIncomingIntent(Intent intent) {
        if (intent == null || !Intent.ACTION_SEND.equals(intent.getAction())) return;
        Uri uri = intent.getParcelableExtra(Intent.EXTRA_STREAM);
        if (uri == null) return;

        // Clear any prior unsubmitted share before copying the new one
        synchronized (this) {
            clearPendingLocked();
        }

        File temp = new File(getCacheDir(), "vigil-share-" + UUID.randomUUID() + ".apk");
        long total = 0L;
        try (InputStream in = getContentResolver().openInputStream(uri);
             FileOutputStream out = new FileOutputStream(temp)) {
            if (in == null) {
                notifyJsError("Could not open the shared file.");
                return;
            }
            byte[] buf = new byte[65536];
            int n;
            while ((n = in.read(buf)) != -1) {
                total += n;
                if (total > MAX_UPLOAD_BYTES) {
                    //noinspection ResultOfMethodCallIgnored
                    temp.delete();
                    notifyJsError("Shared file exceeds the 100 MB safety limit.");
                    return;
                }
                out.write(buf, 0, n);
            }
        } catch (Exception exc) {
            //noinspection ResultOfMethodCallIgnored
            temp.delete();
            notifyJsError("Could not read the shared file safely.");
            return;
        }

        String displayName = queryDisplayName(uri);
        String lowerDisplay = displayName.toLowerCase();
        if (lowerDisplay.endsWith(".apks") || lowerDisplay.endsWith(".xapk") || lowerDisplay.endsWith(".aab")) {
            //noinspection ResultOfMethodCallIgnored
            temp.delete();
            notifyJsError("Not supported, not checked: split app bundles (.apks, .xapk, .aab) are not supported yet.");
            return;
        }
        synchronized (this) {
            pendingApkFile = temp;
            pendingDisplayName = displayName;
            pendingSizeBytes = total;
        }
        notifyJsPending();
    }

    private void notifyJsPending() {
        runOnUiThread(() -> {
            if (getBridge() == null || getBridge().getWebView() == null) return;
            try {
                JSONObject obj = new JSONObject();
                obj.put("name", pendingDisplayName);
                obj.put("sizeBytes", pendingSizeBytes);
                String js = "window.dispatchEvent(new CustomEvent('vigil-shared-apk', {detail:" + obj.toString() + "}));";
                getBridge().getWebView().evaluateJavascript(js, null);
            } catch (Exception ignored) {
            }
        });
    }

    private void notifyJsError(String message) {
        runOnUiThread(() -> {
            if (getBridge() == null || getBridge().getWebView() == null) return;
            String safe = JSONObject.quote(message);
            String js = "window.dispatchEvent(new CustomEvent('vigil-shared-apk-error', {detail:{message:" + safe + "}}));";
            getBridge().getWebView().evaluateJavascript(js, null);
        });
    }

    public class VigilShareBridge {
        @JavascriptInterface
        public String getPendingInfo() {
            synchronized (MainActivity.this) {
                if (pendingApkFile == null || !pendingApkFile.exists()) return "";
                try {
                    JSONObject obj = new JSONObject();
                    obj.put("name", pendingDisplayName);
                    obj.put("sizeBytes", pendingSizeBytes);
                    return obj.toString();
                } catch (Exception e) {
                    return "";
                }
            }
        }

        @JavascriptInterface
        public void clearPending() {
            synchronized (MainActivity.this) {
                clearPendingLocked();
            }
        }

        @JavascriptInterface
        public String uploadPending(String serverBaseUrl, String authToken, String claimedType) {
            File fileCopy;
            String fileName;
            synchronized (MainActivity.this) {
                fileCopy = pendingApkFile;
                fileName = pendingDisplayName;
            }
            if (fileCopy == null || !fileCopy.exists()) {
                return "{\"error\":\"No shared file available.\"}";
            }

            String boundary = "----VigilBoundary" + UUID.randomUUID();
            HttpURLConnection conn = null;
            try {
                String cleanBase = (serverBaseUrl == null || serverBaseUrl.trim().isEmpty())
                        ? "http://127.0.0.1:8000"
                        : serverBaseUrl.trim().replaceAll("/+$", "");
                URL url = new URL(cleanBase + "/api/scans");
                conn = (HttpURLConnection) url.openConnection();
                conn.setRequestMethod("POST");
                conn.setDoOutput(true);
                conn.setChunkedStreamingMode(65536);
                conn.setConnectTimeout(15000);
                conn.setReadTimeout(120000);
                conn.setRequestProperty("Content-Type", "multipart/form-data; boundary=" + boundary);
                if (authToken != null && !authToken.trim().isEmpty()) {
                    conn.setRequestProperty("Authorization", "Bearer " + authToken.trim());
                }

                try (DataOutputStream out = new DataOutputStream(conn.getOutputStream())) {
                    // claimed_type field
                    out.writeBytes("--" + boundary + "\r\n");
                    out.writeBytes("Content-Disposition: form-data; name=\"claimed_type\"\r\n\r\n");
                    out.write((claimedType == null ? "not_sure" : claimedType).getBytes(StandardCharsets.UTF_8));
                    out.writeBytes("\r\n");

                    // file field (streamed directly from disk)
                    out.writeBytes("--" + boundary + "\r\n");
                    out.writeBytes("Content-Disposition: form-data; name=\"file\"; filename=\"" + fileName + "\"\r\n");
                    out.writeBytes("Content-Type: application/vnd.android.package-archive\r\n\r\n");
                    try (FileInputStream fis = new FileInputStream(fileCopy)) {
                        byte[] buf = new byte[65536];
                        int r;
                        while ((r = fis.read(buf)) != -1) {
                            out.write(buf, 0, r);
                        }
                    }
                    out.writeBytes("\r\n--" + boundary + "--\r\n");
                    out.flush();
                }

                int status = conn.getResponseCode();
                InputStream respStream = (status >= 200 && status < 400) ? conn.getInputStream() : conn.getErrorStream();
                StringBuilder sb = new StringBuilder();
                if (respStream != null) {
                    try (BufferedReader br = new BufferedReader(new InputStreamReader(respStream, StandardCharsets.UTF_8))) {
                        String line;
                        while ((line = br.readLine()) != null) sb.append(line);
                    }
                }
                if (status >= 200 && status < 300) {
                    return sb.toString();
                }
                return "{\"error\":\"Upload failed (HTTP " + status + ")\"}";
            } catch (Exception exc) {
                return "{\"error\":\"Could not reach computer server.\"}";
            } finally {
                if (conn != null) conn.disconnect();
                synchronized (MainActivity.this) {
                    clearPendingLocked();
                }
            }
        }
    }
}
