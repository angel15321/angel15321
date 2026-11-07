"""Offline tests: memtrim -- freed heap handed back to the OS once a minute, on its own thread.

Box 11-07 (dry runs, box.sh args): Python objects flat ~100 MB, RSS +48 MB/h from glibc arenas holding freed memory.

  * no glibc (Windows / macOS): start() and trim() are no-ops, the maker line shows nothing
  * a trim records RSS after and what it freed; the maker line shows memory, arenas and the last trim
  * the thread never dies on an error, and never runs the trim on the caller's thread
  * on Linux (the box) the real malloc_trim runs and RssAnon reads

Run:  python3 -m unittest discover -s tests
"""
import os
import sys
import threading
import time
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from arbscan import maker, memtrim  # noqa: E402


class Reset(unittest.TestCase):
    def setUp(self):
        memtrim.stop()
        if memtrim._thread is not None:
            memtrim._thread.join(2)
        memtrim._thread = None
        memtrim._lib = None
        memtrim.last.update(rss_mb=None, freed_mb=0.0, ms=0.0, at=0.0, runs=0)

    tearDown = setUp


class NoGlibc(Reset):
    def test_no_libc_is_a_no_op(self):
        with mock.patch.object(memtrim.ctypes, "CDLL", side_effect=OSError("no libc")):
            self.assertFalse(memtrim.trim())
            self.assertFalse(memtrim.start())
        self.assertIsNone(memtrim._thread)

    def test_no_proc_no_text(self):
        with mock.patch.object(memtrim, "rss_anon_mb", return_value=None):
            self.assertEqual(memtrim.text(), "")


class Fake(Reset):
    def test_trim_records_freed_and_text_shows_it(self):
        calls = []
        memtrim._lib = lambda pad: calls.append(pad) or 1
        rss = iter([300.0, 240.0])
        with mock.patch.object(memtrim, "rss_anon_mb", side_effect=lambda: next(rss)):
            self.assertTrue(memtrim.trim())
        self.assertEqual(calls, [0])
        self.assertAlmostEqual(memtrim.last["freed_mb"], 60.0)
        self.assertEqual(memtrim.last["rss_mb"], 240.0)
        self.assertEqual(memtrim.last["runs"], 1)
        with mock.patch.object(memtrim, "rss_anon_mb", return_value=241.0), \
                mock.patch.dict(os.environ, {"MALLOC_ARENA_MAX": "2"}):
            t = memtrim.text()
        self.assertIn("memory 241 MB", t)
        self.assertIn("arenas 2", t)
        self.assertIn("last trim freed 60 MB", t)

    def test_thread_survives_errors_and_runs_off_the_caller(self):
        seen = []

        def boom(pad):
            seen.append(threading.current_thread().name)
            raise RuntimeError("x")
        memtrim._lib = boom
        with mock.patch.object(memtrim, "rss_anon_mb", return_value=100.0):
            self.assertTrue(memtrim.start(interval=0.01))
            first = memtrim._thread
            self.assertTrue(memtrim.start(interval=0.01))     # once only
            self.assertIs(memtrim._thread, first)
            end = time.time() + 2
            while len(seen) < 3 and time.time() < end:
                time.sleep(0.01)
        self.assertGreaterEqual(len(seen), 3)                  # kept going after the errors
        self.assertEqual(set(seen), {"memtrim"})
        self.assertTrue(first.daemon)

    def test_maker_line_carries_memory(self):
        with mock.patch.object(memtrim, "text", return_value=" · memory 200 MB (arenas 2)"):
            self.assertTrue(maker.stats_text().endswith(" · memory 200 MB (arenas 2)"))


@unittest.skipUnless(sys.platform.startswith("linux"), "glibc + /proc only on Linux")
class RealLinux(Reset):
    def test_real_trim(self):
        self.assertIsNotNone(memtrim.rss_anon_mb())
        junk = [bytearray(4096) for _ in range(20000)]         # ~80 MB, then freed
        del junk
        self.assertTrue(memtrim.trim())
        self.assertEqual(memtrim.last["runs"], 1)
        self.assertGreaterEqual(memtrim.last["freed_mb"], 0.0 - 5)


if __name__ == "__main__":
    unittest.main()
