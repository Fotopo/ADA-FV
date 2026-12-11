package org.adafv.srne;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.job.JobInfo;
import android.app.job.JobParameters;
import android.app.job.JobScheduler;
import android.app.job.JobService;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.os.Build;
import android.util.Log;

import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.Locale;

/** Periodically checks both banks and notifies only connection changes. */
public final class ConnectionJob extends JobService {
    private static final String TAG = "AdaFvConnection";
    private static final String LIVE_URL =
            "https://prueba---srne-1-default-rtdb.firebaseio.com/vivo.json";
    private static final String CHANNEL = "bank_connection";
    private static final String[] BANKS = {"BANCO_1", "BANCO_2"};
    private static final int JOB_ID = 1;
    /** Minimum period Android allows for periodic jobs. */
    private static final long PERIOD_MS = 15 * 60 * 1000L;

    private volatile Thread worker;

    static void schedule(Context context) {
        JobScheduler scheduler = context.getSystemService(JobScheduler.class);
        if (scheduler.getPendingJob(JOB_ID) != null) {
            return;
        }
        scheduler.schedule(new JobInfo.Builder(
                JOB_ID, new ComponentName(context, ConnectionJob.class))
                .setPeriodic(PERIOD_MS)
                .setRequiredNetworkType(JobInfo.NETWORK_TYPE_ANY)
                .setPersisted(true)
                .build());
    }

    /** Creating the channel with the app open also prompts for permission on Android 13+. */
    static void createChannel(Context context) {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            NotificationChannel channel = new NotificationChannel(CHANNEL,
                    "Conexión de los bancos", NotificationManager.IMPORTANCE_HIGH);
            channel.setDescription("Avisa cuando BANCO_1 o BANCO_2 se desconecta o vuelve.");
            context.getSystemService(NotificationManager.class).createNotificationChannel(channel);
        }
    }

    @Override
    public boolean onStartJob(final JobParameters parameters) {
        Thread thread = new Thread(new Runnable() {
            @Override
            public void run() {
                try {
                    checkBanks();
                } catch (Exception error) {
                    // A phone or Firebase failure says nothing about the banks.
                    Log.w(TAG, "Connection check failed", error);
                }
                jobFinished(parameters, false);
            }
        });
        worker = thread;
        thread.start();
        return true;
    }

    @Override
    public boolean onStopJob(JobParameters parameters) {
        Thread thread = worker;
        if (thread != null) {
            thread.interrupt();
        }
        return false;
    }

    private void checkBanks() throws Exception {
        HttpURLConnection connection = (HttpURLConnection) new URL(LIVE_URL).openConnection();
        JSONObject live;
        long now;
        try {
            connection.setConnectTimeout(15000);
            connection.setReadTimeout(15000);
            connection.setUseCaches(false);
            if (connection.getResponseCode() != HttpURLConnection.HTTP_OK) {
                throw new IllegalStateException("HTTP " + connection.getResponseCode());
            }
            // Reading timestamps come from the server, so prefer its clock.
            now = connection.getHeaderFieldDate("Date", System.currentTimeMillis());
            live = new JSONObject(read(connection.getInputStream()));
        } finally {
            connection.disconnect();
        }

        createChannel(this);
        SharedPreferences state = getSharedPreferences("connection", MODE_PRIVATE);
        for (int index = 0; index < BANKS.length; index++) {
            JSONObject reading = live.optJSONObject(BANKS[index]);
            long timestamp = reading == null ? 0 : reading.optLong("timestamp", 0);
            if (timestamp <= 0) {
                continue;
            }
            ConnectionRules.Change change = ConnectionRules.evaluate(
                    state.getBoolean(BANKS[index], false), timestamp, now);
            if (change == ConnectionRules.Change.NONE) {
                continue;
            }
            boolean offline = change == ConnectionRules.Change.DISCONNECTED;
            notifyChange(index, offline, timestamp);
            state.edit().putBoolean(BANKS[index], offline).commit();
        }
    }

    private void notifyChange(int index, boolean offline, long timestamp) {
        Intent open = new Intent(this, MonitorActivity.class)
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TOP
                        | Intent.FLAG_ACTIVITY_SINGLE_TOP);
        Notification.Builder builder = Build.VERSION.SDK_INT >= Build.VERSION_CODES.O
                ? new Notification.Builder(this, CHANNEL)
                : new Notification.Builder(this)
                        .setPriority(Notification.PRIORITY_HIGH)
                        .setDefaults(Notification.DEFAULT_ALL);
        String time = new SimpleDateFormat("d MMM, h:mm a", new Locale("es", "CO"))
                .format(new Date(timestamp));
        builder.setSmallIcon(offline ? android.R.drawable.stat_sys_warning
                        : android.R.drawable.ic_dialog_info)
                .setContentTitle(BANKS[index] + (offline ? " desconectado" : " conectado de nuevo"))
                .setContentText("Última lectura: " + time)
                .setAutoCancel(true)
                .setContentIntent(PendingIntent.getActivity(this, 0, open,
                        PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE));
        // One slot per bank: a reconnection replaces its disconnection notice.
        getSystemService(NotificationManager.class).notify(index + 1, builder.build());
    }

    private static String read(InputStream stream) throws Exception {
        try (InputStream input = stream) {
            ByteArrayOutputStream output = new ByteArrayOutputStream();
            byte[] buffer = new byte[4096];
            int count;
            while ((count = input.read(buffer)) != -1) {
                output.write(buffer, 0, count);
            }
            return output.toString("UTF-8");
        }
    }
}
