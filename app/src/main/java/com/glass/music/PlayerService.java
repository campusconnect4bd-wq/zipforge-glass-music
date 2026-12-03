package com.glass.music;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.IntentFilter;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.media.AudioManager;
import android.content.Intent;
import android.content.pm.ServiceInfo;
import android.graphics.drawable.Icon;
import android.media.MediaMetadata;
import android.media.session.MediaSession;
import android.media.session.PlaybackState;
import android.os.Build;
import android.os.IBinder;

// Foreground media service: keeps the app alive while music plays and shows the
// notification / lock-screen controls (previous, play-pause, next).
public class PlayerService extends Service {
    static MainActivity host;
    static PlayerService inst;
    private MediaSession ms;
    private NotificationManager nm;
    private String title = "Glass Music", artist = "";
    private boolean playing, fg;
    private Bitmap bmp;
    private BroadcastReceiver noisy;

    @Override public IBinder onBind(Intent i) { return null; }

    @Override public void onCreate() {
        super.onCreate();
        inst = this;
        nm = getSystemService(NotificationManager.class);
        NotificationChannel ch = new NotificationChannel("play", "Music playback", NotificationManager.IMPORTANCE_LOW);
        ch.setShowBadge(false);
        nm.createNotificationChannel(ch);
        ms = new MediaSession(this, "GlassMusic");
        ms.setCallback(new MediaSession.Callback() {
            @Override public void onPlay() { cmd("play"); }
            @Override public void onPause() { cmd("pause"); }
            @Override public void onSkipToNext() { cmd("next"); }
            @Override public void onSkipToPrevious() { cmd("prev"); }
        });
        ms.setActive(true);
        noisy = new BroadcastReceiver() {
            @Override public void onReceive(Context c, Intent i) { cmd("pause"); }
        };
        registerReceiver(noisy, new IntentFilter(AudioManager.ACTION_AUDIO_BECOMING_NOISY));
    }

    @Override public int onStartCommand(Intent i, int flags, int id) {
        String a = i == null ? null : i.getAction();
        if ("update".equals(a)) update(i.getStringExtra("t"), i.getStringExtra("a"), i.getBooleanExtra("p", false));
        else if ("close".equals(a)) { cmd("pause"); stopSelf(); }
        else if (a != null) cmd(a);
        else if (!fg) stopSelf();
        return START_NOT_STICKY;
    }

    void update(String t, String a, boolean p) {
        String nt = t == null ? "Glass Music" : t;
        if (!nt.equals(title)) bmp = null;
        title = nt;
        artist = a == null ? "" : a;
        playing = p;
        ms.setMetadata(new MediaMetadata.Builder()
                .putString(MediaMetadata.METADATA_KEY_TITLE, title)
                .putString(MediaMetadata.METADATA_KEY_ARTIST, artist)
                .putBitmap(MediaMetadata.METADATA_KEY_ALBUM_ART, bmp).build());
        ms.setPlaybackState(new PlaybackState.Builder()
                .setActions(PlaybackState.ACTION_PLAY | PlaybackState.ACTION_PAUSE | PlaybackState.ACTION_PLAY_PAUSE
                        | PlaybackState.ACTION_SKIP_TO_NEXT | PlaybackState.ACTION_SKIP_TO_PREVIOUS)
                .setState(p ? PlaybackState.STATE_PLAYING : PlaybackState.STATE_PAUSED, PlaybackState.PLAYBACK_POSITION_UNKNOWN, 1f)
                .build());
        Notification n = build();
        if (p) {
            try {
                if (Build.VERSION.SDK_INT >= 29) startForeground(1, n, ServiceInfo.FOREGROUND_SERVICE_TYPE_MEDIA_PLAYBACK);
                else startForeground(1, n);
                fg = true;
            } catch (Exception e) {
                nm.notify(1, n);
            }
        } else {
            if (fg) { stopForeground(Service.STOP_FOREGROUND_DETACH); fg = false; }
            nm.notify(1, n);
        }
    }

    // Album art for the lock screen / notification (read from the artwork cache).
    void setArt(String id) {
        bmp = id == null || id.isEmpty() ? null : BitmapFactory.decodeFile(new java.io.File(getCacheDir(), "art/" + id + ".jpg").getPath());
        update(title, artist, playing);
    }

    private void cmd(String c) {
        if (host != null) host.js("window.gm&&gm('" + c + "')");
    }

    private PendingIntent pi(String a) {
        return PendingIntent.getService(this, a.hashCode(), new Intent(this, PlayerService.class).setAction(a),
                PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);
    }

    private Notification.Action act(int icon, String label, String a) {
        return new Notification.Action.Builder(Icon.createWithResource(this, icon), label, pi(a)).build();
    }

    private Notification build() {
        PendingIntent open = PendingIntent.getActivity(this, 0,
                new Intent(this, MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP), PendingIntent.FLAG_IMMUTABLE);
        return new Notification.Builder(this, "play")
                .setSmallIcon(R.drawable.ic_note).setLargeIcon(bmp).setContentTitle(title).setContentText(artist)
                .setContentIntent(open).setDeleteIntent(pi("close")).setOngoing(playing).setShowWhen(false)
                .setVisibility(Notification.VISIBILITY_PUBLIC)
                .addAction(act(android.R.drawable.ic_media_previous, "Previous", "prev"))
                .addAction(playing ? act(android.R.drawable.ic_media_pause, "Pause", "pause") : act(android.R.drawable.ic_media_play, "Play", "play"))
                .addAction(act(android.R.drawable.ic_media_next, "Next", "next"))
                .setStyle(new Notification.MediaStyle().setMediaSession(ms.getSessionToken()).setShowActionsInCompactView(0, 1, 2))
                .build();
    }

    @Override public void onDestroy() {
        inst = null;
        nm.cancel(1);
        try { unregisterReceiver(noisy); } catch (Exception ignored) { }
        ms.release();
        super.onDestroy();
    }
}
