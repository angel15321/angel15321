"""Hand freed heap memory back to the OS, once a minute, on its own thread.

Measured 11-07 on the box (dry runs, same args as box.sh): Python's own objects stay flat at ~100 MB while the
process grows ~48 MB/h, because glibc keeps freed memory in per-thread arenas (14-25 threads; the websocket
feeds decode large JSON books many times a second) and never returns it -- the bot was OOM-killed at its 400 MB
limit. MALLOC_ARENA_MAX=2 in the unit cuts the arenas (A/B: ~110 MB lower, ~20 MB/h); malloc_trim(0) returns
what is left free. On a system without glibc (Windows, macOS) this does nothing.

The trim runs on its own thread, never on the trading thread: glibc locks one arena at a time while it trims.
"""
from __future__ import annotations

import ctypes
import ctypes.util
import os
import threading
import time

INTERVAL = 60.0

_lib = None
_thread: threading.Thread | None = None
_stop = threading.Event()
last: dict = {"rss_mb": None, "freed_mb": 0.0, "ms": 0.0, "at": 0.0, "runs": 0}


def _libc():
    global _lib
    if _lib is None:
        try:
            lib = ctypes.CDLL(ctypes.util.find_library("c") or "libc.so.6")
            fn = lib.malloc_trim
            fn.argtypes, fn.restype = [ctypes.c_size_t], ctypes.c_int
            _lib = fn
        except (OSError, AttributeError):
            _lib = False
    return _lib or None


def rss_anon_mb() -> float | None:
    """RssAnon of this process in MB (what the unit's MemoryMax counts), or None off Linux."""
    try:
        with open(f"/proc/{os.getpid()}/status") as f:
            for line in f:
                if line.startswith("RssAnon:"):
                    return int(line.split()[1]) / 1024
    except OSError:
        pass
    return None


def trim() -> bool:
    """One malloc_trim(0); records RSS before/after in `last`. False when there is no glibc."""
    fn = _libc()
    if fn is None:
        return False
    before = rss_anon_mb()
    t0 = time.perf_counter()
    fn(0)
    ms = (time.perf_counter() - t0) * 1000
    after = rss_anon_mb()
    last.update(rss_mb=after, ms=ms, at=time.time(), runs=last["runs"] + 1,
                freed_mb=(before - after) if before is not None and after is not None else 0.0)
    return True


def _loop(interval: float) -> None:
    while not _stop.wait(interval):
        try:
            trim()
        except Exception:      # never take the bot down over housekeeping
            pass


def start(interval: float = INTERVAL) -> bool:
    """Start the trim thread (once). False when there is no glibc malloc_trim here."""
    global _thread
    if _libc() is None:
        return False
    if _thread is None or not _thread.is_alive():
        _stop.clear()
        _thread = threading.Thread(target=_loop, args=(interval,), name="memtrim", daemon=True)
        _thread.start()
    return True


def stop() -> None:
    _stop.set()


def text() -> str:
    """For the 60-s maker line: memory now and what the last trim gave back."""
    rss = rss_anon_mb()
    if rss is None:
        return ""
    arenas = os.environ.get("MALLOC_ARENA_MAX") or "default"
    out = f" · memory {rss:.0f} MB (arenas {arenas}"
    if last["runs"]:
        out += f", last trim freed {last['freed_mb']:.0f} MB in {last['ms']:.0f} ms"
    return out + ")"
