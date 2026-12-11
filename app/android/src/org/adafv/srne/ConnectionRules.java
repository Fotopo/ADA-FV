package org.adafv.srne;

/** Decides when a bank connection change deserves a notification. */
final class ConnectionRules {
    static final long OFFLINE_AFTER_MS = 10 * 60 * 1000L;

    enum Change { NONE, DISCONNECTED, RECONNECTED }

    private ConnectionRules() { }

    static Change evaluate(boolean wasOffline, long lastReadingMs, long nowMs) {
        boolean offline = nowMs - lastReadingMs > OFFLINE_AFTER_MS;
        if (offline == wasOffline) {
            return Change.NONE;
        }
        return offline ? Change.DISCONNECTED : Change.RECONNECTED;
    }
}
