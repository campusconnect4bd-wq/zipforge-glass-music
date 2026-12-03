package com.glass.music;

import android.Manifest;
import android.app.Activity;
import android.content.ContentUris;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.database.Cursor;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.ParcelFileDescriptor;
import android.os.PowerManager;
import android.provider.MediaStore;
import android.view.Display;
import android.view.View;
import android.view.WindowManager;
import android.webkit.JavascriptInterface;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;

import org.json.JSONArray;

import java.io.ByteArrayInputStream;
import java.io.FileInputStream;
import java.io.FilterInputStream;
import java.io.IOException;
import java.io.InputStream;
import java.util.HashMap;
import java.util.Map;

public class MainActivity extends Activity {
    private static final String HOST = "appassets.androidplatform.net";
    private WebView web;
    private ValueCallback<Uri[]> chooser;
    private PowerManager.WakeLock wl;
    private boolean loaded, askedNotif;

    public class Bridge {
        @JavascriptInterface public void keepAwake(boolean on) {
            if (on) {
                if (wl == null) wl = ((PowerManager) getSystemService(POWER_SERVICE)).newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "glassmusic:play");
                if (!wl.isHeld()) wl.acquire();
            } else if (wl != null && wl.isHeld()) wl.release();
        }

        // Reliable app state (playlists, favourites, history, settings) kept in an app file.
        @JavascriptInterface public String getState() { return readState(); }

        @JavascriptInterface public void putState(String s) { writeState(s); }

        @JavascriptInterface public void nowArt(final String id) {
            runOnUiThread(() -> {
                PlayerService s = PlayerService.inst;
                if (s != null) s.setArt(id);
            });
        }

        // Export: opens the Android share sheet with the playlist / backup text.
        @JavascriptInterface public void share(final String name, final String text) {
            runOnUiThread(() -> {
                try {
                    startActivity(Intent.createChooser(new Intent(Intent.ACTION_SEND).setType("text/plain")
                            .putExtra(Intent.EXTRA_SUBJECT, name).putExtra(Intent.EXTRA_TEXT, text), name));
                } catch (Exception ignored) {
                }
            });
        }

        // Delete a song file from the phone (Android 11+ shows the system confirmation dialog).
        @JavascriptInterface public void del(final long id) {
            runOnUiThread(() -> {
                Uri u = ContentUris.withAppendedId(MediaStore.Audio.Media.EXTERNAL_CONTENT_URI, id);
                try {
                    if (Build.VERSION.SDK_INT >= 30)
                        startIntentSenderForResult(MediaStore.createDeleteRequest(getContentResolver(), java.util.Collections.singletonList(u)).getIntentSender(), 4, null, 0, 0, 0);
                    else { getContentResolver().delete(u, null, null); scanAsync(false); }
                } catch (Exception ignored) {
                }
            });
        }

        // Title/artist/state of the current song -> media notification (keeps playing in background).
        @JavascriptInterface public void nowPlaying(final String t, final String a, final boolean p) {
            runOnUiThread(() -> {
                PlayerService s = PlayerService.inst;
                if (s != null) { s.update(t, a, p); return; }
                if (!p) return;
                try {
                    startForegroundService(new Intent(MainActivity.this, PlayerService.class).setAction("update").putExtra("t", t).putExtra("a", a).putExtra("p", true));
                } catch (Exception ignored) {
                }
                if (Build.VERSION.SDK_INT >= 33 && !askedNotif && checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) {
                    askedNotif = true;
                    requestPermissions(new String[]{Manifest.permission.POST_NOTIFICATIONS}, 3);
                }
            });
        }

        // Scan phone audio (2 min or longer). ask=true shows the permission dialog if needed.
        @JavascriptInterface public void scan(final boolean ask) {
            runOnUiThread(() -> {
                if (hasPerm()) scanAsync(ask);
                else if (ask) requestPermissions(new String[]{perm()}, 2);
            });
        }
    }

    private final Object artLock = new Object();

    // Album artwork: embedded picture (or MediaStore thumbnail), downscaled to JPEG and cached on disk.
    private WebResourceResponse art(long id) throws IOException {
        java.io.File dir = new java.io.File(getCacheDir(), "art"), f = new java.io.File(dir, id + ".jpg"), none = new java.io.File(dir, id + ".none");
        synchronized (artLock) {
            dir.mkdirs();
            if (none.exists()) throw new IOException("no art");
            if (!f.exists()) {
                android.graphics.Bitmap bm = null;
                Uri uri = ContentUris.withAppendedId(MediaStore.Audio.Media.EXTERNAL_CONTENT_URI, id);
                android.media.MediaMetadataRetriever m = new android.media.MediaMetadataRetriever();
                try {
                    m.setDataSource(this, uri);
                    byte[] b = m.getEmbeddedPicture();
                    if (b != null) {
                        android.graphics.BitmapFactory.Options o = new android.graphics.BitmapFactory.Options();
                        o.inJustDecodeBounds = true;
                        android.graphics.BitmapFactory.decodeByteArray(b, 0, b.length, o);
                        o.inSampleSize = Math.max(1, Math.max(o.outWidth, o.outHeight) / 512);
                        o.inJustDecodeBounds = false;
                        bm = android.graphics.BitmapFactory.decodeByteArray(b, 0, b.length, o);
                    }
                } catch (Exception ignored) {
                } finally {
                    m.release();
                }
                if (bm == null && Build.VERSION.SDK_INT >= 29) {
                    try {
                        bm = getContentResolver().loadThumbnail(uri, new android.util.Size(512, 512), null);
                    } catch (Exception ignored) {
                    }
                }
                if (bm == null) {
                    none.createNewFile();
                    throw new IOException("no art");
                }
                try (java.io.FileOutputStream o = new java.io.FileOutputStream(f)) {
                    bm.compress(android.graphics.Bitmap.CompressFormat.JPEG, 86, o);
                }
                bm.recycle();
            }
        }
        Map<String, String> h = new HashMap<>();
        h.put("Cache-Control", "max-age=31536000");
        return new WebResourceResponse("image/jpeg", null, 200, "OK", h, new FileInputStream(f));
    }

    private synchronized String readState() {
        for (String n : new String[]{"state.json", "state.bak"}) {
            try {
                java.io.File f = new java.io.File(getFilesDir(), n);
                byte[] b = new byte[(int) f.length()];
                try (FileInputStream in = new FileInputStream(f)) {
                    int off = 0, r;
                    while (off < b.length && (r = in.read(b, off, b.length - off)) > 0) off += r;
                }
                String s = new String(b, "UTF-8");
                new org.json.JSONObject(s);
                return s;
            } catch (Exception ignored) {
            }
        }
        return "";
    }

    private synchronized void writeState(String s) {
        try {
            java.io.File d = getFilesDir(), cu = new java.io.File(d, "state.json"), tmp = new java.io.File(d, "state.tmp"), bak = new java.io.File(d, "state.bak");
            try (java.io.FileOutputStream o = new java.io.FileOutputStream(tmp)) {
                o.write(s.getBytes("UTF-8"));
                o.getFD().sync();
            }
            if (cu.exists()) {
                bak.delete();
                cu.renameTo(bak);
            }
            tmp.renameTo(cu);
        } catch (Exception ignored) {
        }
    }

    void js(String s) {
        if (web != null) web.evaluateJavascript(s, null);
    }

    private String perm() {
        return Build.VERSION.SDK_INT >= 33 ? Manifest.permission.READ_MEDIA_AUDIO : Manifest.permission.READ_EXTERNAL_STORAGE;
    }

    private boolean hasPerm() {
        return checkSelfPermission(perm()) == PackageManager.PERMISSION_GRANTED;
    }

    private void scanAsync(final boolean toast) {
        new Thread(() -> {
            JSONArray a = new JSONArray();
            String[] pr = {MediaStore.Audio.Media._ID, MediaStore.Audio.Media.TITLE, MediaStore.Audio.Media.ARTIST,
                    MediaStore.Audio.Media.DURATION, MediaStore.Audio.Media.IS_RINGTONE,
                    MediaStore.Audio.Media.IS_NOTIFICATION, MediaStore.Audio.Media.IS_ALARM, MediaStore.Audio.Media.ALBUM,
                    MediaStore.Audio.Media.TRACK, MediaStore.Audio.Media.DATA, MediaStore.Audio.Media.DATE_ADDED};
            try (Cursor c = getContentResolver().query(MediaStore.Audio.Media.EXTERNAL_CONTENT_URI, pr,
                    MediaStore.Audio.Media.DURATION + ">=120000", null, null)) {
                while (c != null && c.moveToNext()) {
                    if (c.getInt(4) == 1 || c.getInt(5) == 1 || c.getInt(6) == 1) continue;
                    JSONArray r = new JSONArray();
                    r.put(c.getLong(0));
                    r.put(c.getString(1));
                    r.put(c.getString(2));
                    r.put(c.getLong(3));
                    r.put(c.getString(7));
                    r.put(c.getInt(8));
                    String dp = c.getString(9), fo = "";
                    if (dp != null) {
                        java.io.File pf = new java.io.File(dp).getParentFile();
                        if (pf != null) fo = pf.getName();
                    }
                    r.put(fo);
                    r.put(c.getLong(10));
                    a.put(r);
                }
            } catch (Exception ignored) {
            }
            final String js = "window.onScan&&onScan(" + a + ")";
            runOnUiThread(() -> web.evaluateJavascript(js, null));
        }).start();
    }

    @Override protected void onCreate(Bundle b) {
        super.onCreate(b);
        PlayerService.host = this;
        getWindow().setStatusBarColor(0xFF6D96DA);
        getWindow().setNavigationBarColor(0xFF3B64AA);
        requestHighRefresh();
        web = new WebView(this);
        web.setBackgroundColor(0xFF6D96DA);
        web.setOverScrollMode(View.OVER_SCROLL_NEVER);
        web.setLayerType(View.LAYER_TYPE_HARDWARE, null);
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setAllowFileAccess(false);
        s.setMediaPlaybackRequiresUserGesture(false);
        web.addJavascriptInterface(new Bridge(), "Android");
        web.setWebViewClient(new WebViewClient() {
            @Override public WebResourceResponse shouldInterceptRequest(WebView v, WebResourceRequest r) {
                Uri u = r.getUrl();
                if (!HOST.equals(u.getHost())) return null;
                String p = u.getPath();
                try {
                    if (p != null && p.startsWith("/art/")) return art(Long.parseLong(p.substring(5)));
                    if (p != null && p.startsWith("/a/")) return audio(Long.parseLong(p.substring(3)), header(r, "Range"));
                    if (p == null || p.equals("/")) p = "/index.html";
                    return new WebResourceResponse(p.endsWith(".html") ? "text/html" : "application/octet-stream", "utf-8", getAssets().open(p.substring(1)));
                } catch (Exception e) {
                    return new WebResourceResponse("text/plain", "utf-8", 404, "Not Found", new HashMap<String, String>(), new ByteArrayInputStream(new byte[0]));
                }
            }

            @Override public void onPageFinished(WebView v, String url) {
                loaded = true;
            }
        });
        web.setWebChromeClient(new WebChromeClient() {
            @Override public boolean onShowFileChooser(WebView v, ValueCallback<Uri[]> cb, FileChooserParams p) {
                if (chooser != null) chooser.onReceiveValue(null);
                chooser = cb;
                try {
                    startActivityForResult(p.createIntent(), 1);
                } catch (Exception e) {
                    chooser = null;
                    return false;
                }
                return true;
            }
        });
        setContentView(web);
        web.loadUrl("https://" + HOST + "/index.html");
    }

    private static String header(WebResourceRequest r, String name) {
        for (Map.Entry<String, String> e : r.getRequestHeaders().entrySet())
            if (e.getKey().equalsIgnoreCase(name)) return e.getValue();
        return null;
    }

    // Streams one MediaStore audio file with HTTP Range support so seeking is instant.
    private WebResourceResponse audio(long id, String range) throws IOException {
        Uri uri = ContentUris.withAppendedId(MediaStore.Audio.Media.EXTERNAL_CONTENT_URI, id);
        ParcelFileDescriptor pfd = getContentResolver().openFileDescriptor(uri, "r");
        if (pfd == null) throw new IOException("no fd");
        long size = pfd.getStatSize(), start = 0, end = size - 1;
        boolean partial = false;
        if (range != null && range.startsWith("bytes=")) {
            try {
                String[] pr = range.substring(6).split("-", 2);
                if (pr[0].isEmpty()) {
                    start = Math.max(0, size - Long.parseLong(pr[1]));
                } else {
                    start = Long.parseLong(pr[0]);
                    if (pr.length > 1 && !pr[1].isEmpty()) end = Math.min(end, Long.parseLong(pr[1]));
                }
                partial = true;
            } catch (RuntimeException e) {
                start = 0;
                end = size - 1;
            }
        }
        String mime = getContentResolver().getType(uri);
        if (mime == null) mime = "audio/mpeg";
        Map<String, String> h = new HashMap<>();
        h.put("Accept-Ranges", "bytes");
        h.put("Access-Control-Allow-Origin", "*");
        if (start >= size || start > end) {
            pfd.close();
            h.put("Content-Range", "bytes */" + size);
            return new WebResourceResponse(mime, null, 416, "Range Not Satisfiable", h, new ByteArrayInputStream(new byte[0]));
        }
        long len = end - start + 1;
        FileInputStream in = new FileInputStream(pfd.getFileDescriptor());
        in.getChannel().position(start);
        h.put("Content-Length", String.valueOf(len));
        if (partial) h.put("Content-Range", "bytes " + start + "-" + end + "/" + size);
        return new WebResourceResponse(mime, null, partial ? 206 : 200, partial ? "Partial Content" : "OK", h, new Slice(in, len, pfd));
    }

    private static class Slice extends FilterInputStream {
        private long left;
        private final ParcelFileDescriptor pfd;

        Slice(InputStream in, long len, ParcelFileDescriptor p) {
            super(in);
            left = len;
            pfd = p;
        }

        @Override public int read() throws IOException {
            if (left <= 0) return -1;
            int r = super.read();
            if (r >= 0) left--;
            return r;
        }

        @Override public int read(byte[] b, int o, int l) throws IOException {
            if (left <= 0) return -1;
            int r = super.read(b, o, (int) Math.min(l, left));
            if (r > 0) left -= r;
            return r;
        }

        @Override public long skip(long n) throws IOException {
            long s = super.skip(Math.min(n, left));
            left -= s;
            return s;
        }

        @Override public int available() throws IOException {
            return (int) Math.min(super.available(), left);
        }

        @Override public void close() throws IOException {
            try {
                super.close();
            } finally {
                try {
                    pfd.close();
                } catch (IOException ignored) {
                }
            }
        }
    }

    // Ask for 90 Hz (lowest mode >= 90), else the highest the screen supports.
    private void requestHighRefresh() {
        Display d = getWindowManager().getDefaultDisplay();
        Display.Mode cur = d.getMode(), best = null;
        for (Display.Mode m : d.getSupportedModes()) {
            if (m.getPhysicalWidth() != cur.getPhysicalWidth() || m.getPhysicalHeight() != cur.getPhysicalHeight()) continue;
            if (best == null) { best = m; continue; }
            float r = m.getRefreshRate(), q = best.getRefreshRate();
            boolean ok = r >= 89.5f, qok = q >= 89.5f;
            if ((ok && !qok) || (ok && qok && r < q) || (!ok && !qok && r > q)) best = m;
        }
        if (best != null) {
            WindowManager.LayoutParams lp = getWindow().getAttributes();
            lp.preferredDisplayModeId = best.getModeId();
            lp.preferredRefreshRate = best.getRefreshRate();
            getWindow().setAttributes(lp);
        }
    }

    @Override protected void onResume() {
        super.onResume();
        if (loaded && hasPerm()) scanAsync(false);
    }

    @Override public void onRequestPermissionsResult(int code, String[] perms, int[] res) {
        if (code == 2 && res.length > 0 && res[0] == PackageManager.PERMISSION_GRANTED) scanAsync(false);
    }

    @Override protected void onActivityResult(int req, int res, Intent data) {
        if (req == 4) scanAsync(false);
        if (req == 1 && chooser != null) {
            chooser.onReceiveValue(WebChromeClient.FileChooserParams.parseResult(res, data));
            chooser = null;
        }
    }

    @Override public void onBackPressed() {
        if (web.canGoBack()) web.goBack(); else moveTaskToBack(true);
    }

    @Override protected void onDestroy() {
        if (wl != null && wl.isHeld()) wl.release();
        if (PlayerService.host == this) PlayerService.host = null;
        stopService(new Intent(this, PlayerService.class));
        web.destroy();
        super.onDestroy();
    }
}
