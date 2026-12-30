package com.rajatkulkarni.apkriskanalyser;

import android.content.ContentResolver;
import android.content.Context;
import android.content.Intent;
import android.database.Cursor;
import android.net.Uri;
import android.os.Build;
import android.provider.OpenableColumns;

import com.getcapacitor.JSObject;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.CapacitorPlugin;

import java.io.BufferedInputStream;
import java.io.BufferedOutputStream;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.UUID;

/**
 * Local Capacitor plugin bridging Android ACTION_SEND share intents safely into Vigil.
 *
 * Security rules:
 * - Never executes, installs, or opens the shared APK.
 * - Uses random UUID temp filenames inside app-private cache/shared_scans/.
 * - Enforces max upload size (100 MB) and ZIP magic header before accepting.
 * - Deletes the temporary cache copy immediately after upload (success or failure) or discard.
 * - Streams directly from disk via HttpURLConnection so 100 MB files never bloat WebView RAM.
 */
@CapacitorPlugin(name = "ShareToScan")
public class ShareToScanPlugin extends Plugin {

    private static final long MAX_UPLOAD_BYTES = 100L * 1024L * 1024L;
    private static final String CACHE_SUBDIR = "shared_scans";

    private static final Object LOCK = new Object();
    private static File pendingFile;
    private static String pendingFilename;
    private static long pendingSizeBytes;
    private static String pendingMimeType;
    private static String pendingError;

    private static ShareToScanPlugin activeInstance;

    @Override
    public void load() {
        super.load();
        activeInstance = this;
    }

    @Override
    protected void handleOnDestroy() {
        if (activeInstance == this) {
            activeInstance = null;
        }
        super.handleOnDestroy();
    }

    static void cleanupStaleCache(Context context) {
        File dir = new File(context.getCacheDir(), CACHE_SUBDIR);
        if (!dir.isDirectory()) {
            return;
        }
        File[] files = dir.listFiles();
        if (files == null) {
            return;
        }
        synchronized (LOCK) {
            for (File f : files) {
                if (pendingFile == null || !f.getAbsolutePath().equals(pendingFile.getAbsolutePath())) {
                    //noinspection ResultOfMethodCallIgnored
                    f.delete();
                }
            }
        }
    }

    static void handleIncomingIntent(Context context, Intent intent) {
        if (intent == null || !Intent.ACTION_SEND.equals(intent.getAction())) {
            return;
        }

        Uri streamUri = getStreamUri(intent);
        if (streamUri == null) {
            return;
        }

        clearPendingLocked();

        ContentResolver resolver = context.getContentResolver();
        String mimeType = intent.getType();
        if (mimeType == null || mimeType.trim().isEmpty()) {
            mimeType = resolver.getType(streamUri);
        }
        String displayName = sanitizeDisplayName(queryDisplayName(resolver, streamUri));
        long reportedSize = queryFileSize(resolver, streamUri);

        boolean mimeLooksApk = mimeType != null
                && (mimeType.equalsIgnoreCase("application/vnd.android.package-archive")
                || (mimeType.equalsIgnoreCase("application/octet-stream")
                && displayName.toLowerCase().endsWith(".apk")));

        if (!mimeLooksApk && !displayName.toLowerCase().endsWith(".apk")) {
            setPendingError("This shared file does not look like an Android app (.apk) file. Nothing was opened or installed.");
            notifyWebView();
            return;
        }

        if (reportedSize > MAX_UPLOAD_BYTES) {
            setPendingError("This shared file is larger than the 100 MB limit. Nothing was opened or installed.");
            notifyWebView();
            return;
        }

        File cacheDir = new File(context.getCacheDir(), CACHE_SUBDIR);
        if (!cacheDir.exists() && !cacheDir.mkdirs()) {
            setPendingError("Could not prepare temporary storage for the shared file.");
            notifyWebView();
            return;
        }

        File temp = new File(cacheDir, "share-" + UUID.randomUUID() + ".upload");
        long total = 0L;
        byte[] header = new byte[4];
        int headerRead = 0;

        try (InputStream rawIn = resolver.openInputStream(streamUri)) {
            if (rawIn == null) {
                setPendingError("Could not read the shared file. Try picking it directly from Vigil.");
                notifyWebView();
                return;
            }
            try (BufferedInputStream in = new BufferedInputStream(rawIn);
                 BufferedOutputStream out = new BufferedOutputStream(new FileOutputStream(temp))) {
                byte[] buffer = new byte[64 * 1024];
                int n;
                while ((n = in.read(buffer)) != -1) {
                    if (headerRead < 4) {
                        int copy = Math.min(4 - headerRead, n);
                        System.arraycopy(buffer, 0, header, headerRead, copy);
                        headerRead += copy;
                    }
                    total += n;
                    if (total > MAX_UPLOAD_BYTES) {
                        throw new IOException("file_too_large");
                    }
                    out.write(buffer, 0, n);
                }
            }
        } catch (IOException exc) {
            //noinspection ResultOfMethodCallIgnored
            temp.delete();
            if ("file_too_large".equals(exc.getMessage())) {
                setPendingError("This shared file is larger than the 100 MB limit. The copy was deleted.");
            } else {
                setPendingError("Could not copy the shared file safely. Nothing was opened or installed.");
            }
            notifyWebView();
            return;
        } catch (SecurityException exc) {
            //noinspection ResultOfMethodCallIgnored
            temp.delete();
            setPendingError("Permission to read the shared file expired. Please share it again.");
            notifyWebView();
            return;
        }

        if (total <= 0) {
            //noinspection ResultOfMethodCallIgnored
            temp.delete();
            setPendingError("The shared file is empty.");
            notifyWebView();
            return;
        }

        if (!isZipMagic(header, headerRead)) {
            //noinspection ResultOfMethodCallIgnored
            temp.delete();
            setPendingError("This shared file is not a valid Android app package (missing ZIP header). The copy was deleted.");
            notifyWebView();
            return;
        }

        synchronized (LOCK) {
            pendingFile = temp;
            pendingFilename = displayName;
            pendingSizeBytes = total;
            pendingMimeType = mimeType != null ? mimeType : "application/vnd.android.package-archive";
            pendingError = null;
        }
        notifyWebView();
    }

    @SuppressWarnings("deprecation")
    private static Uri getStreamUri(Intent intent) {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
            return intent.getParcelableExtra(Intent.EXTRA_STREAM, Uri.class);
        }
        return intent.getParcelableExtra(Intent.EXTRA_STREAM);
    }

    private static boolean isZipMagic(byte[] header, int len) {
        if (len < 4 || header[0] != 'P' || header[1] != 'K') {
            return false;
        }
        return (header[2] == 3 && header[3] == 4)
                || (header[2] == 5 && header[3] == 6)
                || (header[2] == 7 && header[3] == 8);
    }

    private static String sanitizeDisplayName(String raw) {
        if (raw == null || raw.trim().isEmpty()) {
            return "shared.apk";
        }
        String normalized = raw.replace("\\", "/");
        int slash = normalized.lastIndexOf('/');
        String base = slash >= 0 ? normalized.substring(slash + 1) : normalized;
        base = base.replaceAll("[\\r\\n\\x00]", "").trim();
        if (base.isEmpty()) {
            return "shared.apk";
        }
        return base.length() > 160 ? base.substring(0, 160) : base;
    }

    private static String queryDisplayName(ContentResolver resolver, Uri uri) {
        try (Cursor cursor = resolver.query(uri, new String[]{OpenableColumns.DISPLAY_NAME}, null, null, null)) {
            if (cursor != null && cursor.moveToFirst()) {
                int idx = cursor.getColumnIndex(OpenableColumns.DISPLAY_NAME);
                if (idx >= 0 && !cursor.isNull(idx)) {
                    return cursor.getString(idx);
                }
            }
        } catch (Exception ignored) {
            // Fall back to URI last segment or default name
        }
        String last = uri.getLastPathSegment();
        return last != null ? last : "shared.apk";
    }

    private static long queryFileSize(ContentResolver resolver, Uri uri) {
        try (Cursor cursor = resolver.query(uri, new String[]{OpenableColumns.SIZE}, null, null, null)) {
            if (cursor != null && cursor.moveToFirst()) {
                int idx = cursor.getColumnIndex(OpenableColumns.SIZE);
                if (idx >= 0 && !cursor.isNull(idx)) {
                    return cursor.getLong(idx);
                }
            }
        } catch (Exception ignored) {
            // Size checked while streaming regardless
        }
        return -1L;
    }

    private static void setPendingError(String message) {
        synchronized (LOCK) {
            clearPendingFileOnly();
            pendingError = message;
        }
    }

    private static void clearPendingFileOnly() {
        if (pendingFile != null) {
            //noinspection ResultOfMethodCallIgnored
            pendingFile.delete();
            pendingFile = null;
        }
        pendingFilename = null;
        pendingSizeBytes = 0L;
        pendingMimeType = null;
    }

    private static void clearPendingLocked() {
        synchronized (LOCK) {
            clearPendingFileOnly();
            pendingError = null;
        }
    }

    private static JSObject buildPendingSnapshot() {
        JSObject obj = new JSObject();
        synchronized (LOCK) {
            boolean hasFile = pendingFile != null && pendingFile.isFile();
            obj.put("pending", hasFile);
            if (hasFile) {
                obj.put("filename", pendingFilename);
                obj.put("sizeBytes", pendingSizeBytes);
                obj.put("mimeType", pendingMimeType);
            }
            if (pendingError != null) {
                obj.put("error", pendingError);
            }
        }
        return obj;
    }

    private static void notifyWebView() {
        ShareToScanPlugin inst = activeInstance;
        if (inst != null) {
            inst.notifyListeners("sharedApkReceived", buildPendingSnapshot(), true);
        }
    }

    @PluginMethod
    public void getPendingShare(PluginCall call) {
        JSObject snapshot = buildPendingSnapshot();
        synchronized (LOCK) {
            // Error is delivered once on read
            pendingError = null;
        }
        call.resolve(snapshot);
    }

    @PluginMethod
    public void discardPendingShare(PluginCall call) {
        clearPendingLocked();
        JSObject res = new JSObject();
        res.put("discarded", true);
        call.resolve(res);
    }

    @PluginMethod
    public void uploadPendingShare(PluginCall call) {
        String serverUrl = call.getString("serverUrl", "").trim().replaceAll("/+$", "");
        String authToken = call.getString("authToken", "");
        String claimedType = call.getString("claimedType", "not_sure");
        String pastedMessage = call.getString("pastedMessage", "");

        if (serverUrl.isEmpty()) {
            serverUrl = "http://127.0.0.1:8000";
        }

        // Defense in depth: only allow plain HTTP to localhost or RFC1918 LAN addresses.
        try {
            URL parsed = new URL(serverUrl);
            String protocol = parsed.getProtocol().toLowerCase();
            if (!"https".equals(protocol) && !("http".equals(protocol) && isLocalOrPrivateHost(parsed.getHost()))) {
                call.reject("Refusing unencrypted HTTP to a public host. Use HTTPS or a trusted local LAN/USB address.");
                return;
            }
        } catch (Exception exc) {
            call.reject("Invalid server address. Check Connection settings and retry.");
            return;
        }

        final File fileToUpload;
        final String filename;
        synchronized (LOCK) {
            if (pendingFile == null || !pendingFile.isFile()) {
                call.reject("No shared app file is waiting to be checked.");
                return;
            }
            fileToUpload = pendingFile;
            filename = pendingFilename != null ? pendingFilename : "shared.apk";
            // Detach immediately so concurrent calls cannot double-upload
            pendingFile = null;
            pendingFilename = null;
            pendingSizeBytes = 0L;
            pendingMimeType = null;
            pendingError = null;
        }

        final String finalUrl = serverUrl + "/api/scans";
        final String boundary = "----VigilBoundary" + UUID.randomUUID().toString().replace("-", "");

        new Thread(() -> {
            HttpURLConnection conn = null;
            try {
                URL url = new URL(finalUrl);
                conn = (HttpURLConnection) url.openConnection();
                conn.setRequestMethod("POST");
                conn.setDoOutput(true);
                conn.setChunkedStreamingMode(64 * 1024);
                conn.setConnectTimeout(15_000);
                conn.setReadTimeout(120_000);
                conn.setRequestProperty("Accept", "application/json");
                conn.setRequestProperty("Content-Type", "multipart/form-data; boundary=" + boundary);
                if (authToken != null && !authToken.trim().isEmpty()) {
                    conn.setRequestProperty("Authorization", "Bearer " + authToken.trim());
                }

                try (OutputStream out = new BufferedOutputStream(conn.getOutputStream())) {
                    writeFormField(out, boundary, "claimed_type", claimedType != null ? claimedType : "not_sure");
                    if (pastedMessage != null && !pastedMessage.trim().isEmpty()) {
                        writeFormField(out, boundary, "pasted_message", pastedMessage.trim());
                    }

                    String safeHeaderName = filename.replace("\"", "_");
                    String filePartHeader = "--" + boundary + "\r\n"
                            + "Content-Disposition: form-data; name=\"file\"; filename=\"" + safeHeaderName + "\"\r\n"
                            + "Content-Type: application/vnd.android.package-archive\r\n\r\n";
                    out.write(filePartHeader.getBytes(StandardCharsets.UTF_8));

                    try (BufferedInputStream in = new BufferedInputStream(new FileInputStream(fileToUpload))) {
                        byte[] buf = new byte[64 * 1024];
                        int read;
                        while ((read = in.read(buf)) != -1) {
                            out.write(buf, 0, read);
                        }
                    }

                    String end = "\r\n--" + boundary + "--\r\n";
                    out.write(end.getBytes(StandardCharsets.UTF_8));
                    out.flush();
                }

                int code = conn.getResponseCode();
                InputStream respStream = code >= 200 && code < 300 ? conn.getInputStream() : conn.getErrorStream();
                String body = readStreamUtf8(respStream);

                if (code >= 200 && code < 300) {
                    JSObject result = new JSObject(body);
                    call.resolve(result);
                } else {
                    String detail = "Upload failed (" + code + ")";
                    try {
                        JSObject errJson = new JSObject(body);
                        String serverDetail = errJson.getString("detail");
                        if (serverDetail != null && !serverDetail.isEmpty()) {
                            detail = serverDetail;
                        }
                    } catch (Exception ignored) {
                        // Keep HTTP status message
                    }
                    call.reject(detail);
                }
            } catch (Exception exc) {
                call.reject("Could not reach your computer server. Check USB or Wi-Fi connection and retry.");
            } finally {
                if (conn != null) {
                    conn.disconnect();
                }
                // Non-negotiable: always delete cached copy of the shared APK, success or failure
                //noinspection ResultOfMethodCallIgnored
                fileToUpload.delete();
            }
        }).start();
    }

    private static void writeFormField(OutputStream out, String boundary, String name, String value) throws IOException {
        String part = "--" + boundary + "\r\n"
                + "Content-Disposition: form-data; name=\"" + name + "\"\r\n\r\n"
                + value + "\r\n";
        out.write(part.getBytes(StandardCharsets.UTF_8));
    }

    private static boolean isLocalOrPrivateHost(String host) {
        if (host == null) {
            return false;
        }
        String h = host.toLowerCase();
        if ("localhost".equals(h) || "127.0.0.1".equals(h) || "::1".equals(h) || "[::1]".equals(h)) {
            return true;
        }
        String[] parts = h.split("\\.");
        if (parts.length != 4) {
            return false;
        }
        try {
            int a = Integer.parseInt(parts[0]);
            int b = Integer.parseInt(parts[1]);
            int c = Integer.parseInt(parts[2]);
            int d = Integer.parseInt(parts[3]);
            if (a < 0 || a > 255 || b < 0 || b > 255 || c < 0 || c > 255 || d < 0 || d > 255) {
                return false;
            }
            return a == 10 || (a == 192 && b == 168) || (a == 172 && b >= 16 && b <= 31);
        } catch (NumberFormatException exc) {
            return false;
        }
    }

    private static String readStreamUtf8(InputStream in) throws IOException {
        if (in == null) {
            return "";
        }
        try (InputStream stream = in; ByteArrayOutputStream baos = new ByteArrayOutputStream()) {
            byte[] buf = new byte[4096];
            int n;
            while ((n = stream.read(buf)) != -1) {
                baos.write(buf, 0, n);
            }
            return baos.toString(StandardCharsets.UTF_8.name());
        }
    }
}
