/** Simplified state owner used by Android lifecycle callbacks. */
final class State {
    enum Status { IDLE, ACTIVE, PAUSED, DESTROYED }
    private Status status = Status.IDLE;

    void onResume() { status = Status.ACTIVE; }
    void onPause() { status = Status.PAUSED; }
    void onDestroy() { status = Status.DESTROYED; }
    Status current() { return status; }
}
