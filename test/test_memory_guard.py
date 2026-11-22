"""memory_guard: a test run stops before it exhausts the machine's memory
(01nov2026: a full run's workers held about 22 GB and macOS restarted)."""
import functools
import os
import types

import memory_guard as mg

_VM = """Mach Virtual Memory Statistics: (page size of 16384 bytes)
Pages free:                                  1000.
Pages active:                                5000.
Pages inactive:                               200.
Pages speculative:                             50.
Pages throttled:                                0.
Pages wired down:                             900.
Pages purgeable:                               10.
"""


def test_available_bytes_reads_vm_stat():
    assert mg.available_bytes(_VM) == (1000 + 200 + 50 + 10) * 16384
    assert mg.available_bytes("nothing here") is None
    live = mg.available_bytes()
    assert live is None or live > 0


_MEMINFO = """MemTotal:        8131072 kB
MemFree:          912345 kB
MemAvailable:    5242880 kB
Buffers:           12345 kB
"""


def test_available_bytes_reads_proc_meminfo():
    assert mg.available_bytes(meminfo_text=_MEMINFO) == 5 * 2**30
    assert mg.available_bytes(meminfo_text="nothing here") is None


def test_available_bytes_reads_linux_where_vm_stat_is_absent(monkeypatch):
    """GitHub's Linux runner has no vm_stat, so the guard read None and
    never acted while eight workers exhausted its 8 GB (14nov2026)."""
    def no_vm_stat(cmd, **_kw):
        raise FileNotFoundError(cmd[0])
    monkeypatch.setattr(mg.subprocess, "run", no_vm_stat)
    monkeypatch.setattr(mg, "_read_meminfo", lambda: _MEMINFO)
    assert mg.available_bytes() == 5 * 2**30


def test_total_bytes_reads_the_machine():
    assert mg.total_bytes(sysctl_text="103079215104\n") == 96 * 2**30
    assert mg.total_bytes(meminfo_text=_MEMINFO) == 8131072 * 1024
    assert mg.total_bytes(sysctl_text="") is None
    assert mg.total_bytes(meminfo_text="") is None
    live = mg.total_bytes()
    assert live is None or live > 2**30


def test_the_floor_scales_with_the_machine():
    """A fixed 8 GB floor stops an 8 GB machine before its first test."""
    assert mg.floor_for(96 * 2**30) == 8 * 2**30
    assert mg.floor_for(8 * 2**30) == int(0.8 * 2**30)
    assert mg.floor_for(None) == mg.FLOOR_BYTES


def test_the_worker_cap_scales_with_the_machine():
    assert mg.worker_cap(96 * 2**30, 8) == 3 * 2**30
    assert mg.worker_cap(8 * 2**30, 2) == 2 * 2**30
    assert mg.worker_cap(None, 2) == mg.WORKER_CAP_BYTES
    assert mg.worker_cap(4 * 2**30, None) == 2 * 2**30


def test_trim_worker_uses_the_machines_cap(monkeypatch):
    """Two workers on an 8 GB runner are trimmed past 2 GB, not 3 GB."""
    monkeypatch.setattr(mg, "total_bytes", lambda: 8 * 2**30)
    monkeypatch.setenv("PYTEST_XDIST_WORKER_COUNT", "2")
    assert mg.trim_worker(rss=int(2.5 * 2**30), state={}) is True
    assert mg.trim_worker(rss=int(1.5 * 2**30), state={}) is False


def test_the_watchdog_stops_at_the_machines_floor(monkeypatch):
    """On an 8 GB machine 2 GB available runs on; 0.5 GB stops the run,
    naming the floor it fell under."""
    import threading
    stopped = []
    stop = threading.Event()

    def fake_stop(avail, floor):
        stopped.append((avail, floor))
        stop.set()
    monkeypatch.setattr(mg, "total_bytes", lambda: 8 * 2**30)
    monkeypatch.setattr(mg, "_stop", fake_stop)
    monkeypatch.setattr(mg, "available_bytes", lambda: 2 * 2**30)
    t = mg.start_watchdog(interval=0.01, stop=stop)
    t.join(0.1)
    assert stopped == []
    monkeypatch.setattr(mg, "available_bytes", lambda: 2**29)
    t.join(2)
    stop.set()
    assert stopped and stopped[0] == (2**29, int(0.8 * 2**30))


def test_the_stop_message_names_the_floor():
    msg = mg._stop_message(2**29, int(0.8 * 2**30))
    assert "0.5 GB available" in msg and "under the 0.8 GB floor" in msg


def test_rss_bytes_reads_this_process():
    assert mg.rss_bytes() > 10 * 2**20
    assert mg.rss_bytes(pid=os.getpid()) > 0


def test_clear_caches_empties_only_caches():
    mod = types.ModuleType("fake_mod")

    @functools.lru_cache(maxsize=None)
    def built(x):
        return [x]
    built.__module__ = "fake_mod"
    built(1)
    mod.built = built
    mod._PAIR_CACHE = {"a": 1}
    mod._TRUTH = {"kept": 1}
    mod._EMPTY_CACHE = {}
    assert mg.clear_caches([mod]) == 2
    assert mod._PAIR_CACHE == {} and mod._TRUTH == {"kept": 1}
    assert built.cache_info().currsize == 0


def test_trim_worker_acts_only_over_the_cap():
    assert mg.trim_worker(cap=100, rss=50, state={}) is False
    assert mg.trim_worker(cap=100, rss=None, state={}) is False \
        or mg.rss_bytes() is not None
    assert mg.trim_worker(cap=100, rss=200, state={}) is True


def test_a_trim_that_frees_nothing_waits_for_the_worker_to_grow(monkeypatch):
    """The memory a trim frees stays the process's, so its resident size
    hardly falls: a worker past its cap was trimmed again at every module
    after the first, 494 trims of about 1.6 s each with the caches thrown
    away every time (the 22nov2026 batch-end run).  It is trimmed again
    only once it has grown past its size after the last trim."""
    trims = []
    monkeypatch.setattr(mg, "clear_caches", lambda mods: trims.append(1))
    monkeypatch.setattr(mg.gc, "collect", lambda: 0)
    cap, state = 3 * 2**30, {}
    grow = mg.regrowth(cap)
    assert grow == 512 * 2**20
    assert mg.trim_worker(cap=cap, rss=cap + 1, state=state) is True
    assert mg.trim_worker(cap=cap, rss=cap + 1, state=state) is False
    assert mg.trim_worker(cap=cap, rss=cap + 1 + grow, state=state) is False
    assert mg.trim_worker(cap=cap, rss=cap + 2 + grow, state=state) is True
    assert len(trims) == 2


def test_a_trim_that_frees_memory_leaves_the_cap_in_charge(monkeypatch):
    """Measured after the trim: a worker back under its cap is trimmed at
    the cap again, not at its old size."""
    sizes = iter([5000, 1000, 4500, 1200])
    monkeypatch.setattr(mg, "rss_bytes", lambda: next(sizes))
    monkeypatch.setattr(mg, "clear_caches", lambda mods: 0)
    monkeypatch.setattr(mg.gc, "collect", lambda: 0)
    state = {}
    assert mg.trim_worker(cap=4000, state=state) is True
    assert state == {"after": 1000}
    assert mg.trim_worker(cap=4000, state=state) is True


def test_the_regrowth_scales_with_a_small_cap():
    assert mg.regrowth(3 * 2**30) == 512 * 2**20
    assert mg.regrowth(int(0.8 * 2**30)) == int(0.8 * 2**30) // 4


def test_too_low():
    assert mg.too_low(1, floor=2) and not mg.too_low(3, floor=2)
    assert not mg.too_low(None, floor=2)


def test_children_and_test_modules():
    assert mg._children(os.getpid()) == [] or all(isinstance(p, int)
                                                  for p in mg._children(os.getpid()))
    assert any(m.__name__ == "memory_guard" for m in mg._test_modules())


def test_start_watchdog_runs_until_it_is_told_to_stop():
    """A watchdog a test starts is stopped by it: one left running spawned
    vm_stat every 10 ms in its worker for the rest of the run, and a fake
    Popen in a later test recorded it (02nov2026)."""
    import threading
    stop = threading.Event()
    t = mg.start_watchdog(interval=0.01, floor=0, stop=stop)
    assert t.daemon and t.is_alive()
    stop.set()
    t.join(2)
    assert not t.is_alive()


def test_the_guard_starts_once_and_only_in_the_controlling_process(
        monkeypatch):
    """A nested pytest run inside a worker configures without workerinput;
    it must not start a second watchdog there (02nov2026)."""
    import types
    import conftest
    started = []
    monkeypatch.setattr(mg, "start_watchdog", lambda: started.append(1))
    monkeypatch.setattr(mg, "_STARTED", False, raising=False)
    monkeypatch.delenv("DASH_NO_MEMORY_GUARD", raising=False)
    cfg = types.SimpleNamespace()
    monkeypatch.setenv("PYTEST_XDIST_WORKER", "gw3")
    conftest._start_memory_guard(cfg)
    assert started == []
    monkeypatch.delenv("PYTEST_XDIST_WORKER")
    conftest._start_memory_guard(cfg)
    conftest._start_memory_guard(cfg)
    assert started == [1]


def test_memo_build_keeps_a_builds_result_by_its_arguments():
    """conftest.memo_build: one build per distinct argument content, at
    most *maxsize* kept, emptied by the guard's clear_caches."""
    import conftest
    calls = []

    @conftest.memo_build(maxsize=2)
    def build(mode, spec):
        calls.append((mode, spec["k"]))
        return object()

    a = build("saved", {"k": 1, "j": [1]})
    assert build("saved", {"j": [1], "k": 1}) is a          # same content
    assert build("served", {"k": 1, "j": [1]}) is not a
    build("saved", {"k": 2, "j": [1]})                       # evicts the first
    assert build("saved", {"k": 1, "j": [1]}) is not a
    assert len(calls) == 4
    build.cache_clear()
    build("saved", {"k": 2, "j": [1]})
    assert len(calls) == 5
    assert build.__module__ == __name__
    # Anything JSON cannot write is keyed by identity, not by a repr two
    # different objects can share.
    one, two = [object()], [object()]
    calls.clear()

    @conftest.memo_build()
    def by_obj(o):
        calls.append(o)
        return len(calls)

    assert by_obj(one[0]) == by_obj(one[0]) == 1
    assert by_obj(two[0]) == 2


def test_rewrites_are_cached_only_while_tests_are_collected(monkeypatch,
                                                           tmp_path):
    """conftest._cache_rewrites lets pytest keep its rewritten test modules
    (under a cache folder, never beside the source) while collecting,
    where PYTHONDONTWRITEBYTECODE made every worker rewrite all of them on
    every run (02nov2026); _stop_caching_rewrites puts both settings back
    before any test runs, so nothing a test writes and imports is cached."""
    import sys
    import conftest
    monkeypatch.setattr(sys, "dont_write_bytecode", True)
    monkeypatch.setattr(sys, "pycache_prefix", None)
    saved = conftest._cache_rewrites(str(tmp_path / "pyc"))
    assert sys.dont_write_bytecode is False
    assert sys.pycache_prefix == str(tmp_path / "pyc")
    conftest._stop_caching_rewrites(saved)
    assert sys.dont_write_bytecode is True and sys.pycache_prefix is None
    # Where bytecode is written anyway, nothing changes.
    monkeypatch.setattr(sys, "dont_write_bytecode", False)
    assert conftest._cache_rewrites(str(tmp_path / "pyc")) is None
    assert sys.pycache_prefix is None
    conftest._stop_caching_rewrites(None)
    assert sys.dont_write_bytecode is False
