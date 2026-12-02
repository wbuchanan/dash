"""Helpers of ``test/test_stale_cue_browser.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_stale_cue_browser`` takes
them back by name."""
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)
import responsive_probe  # noqa: E402


def _run_chrome(page, timeout=90):
    chrome = responsive_probe.find_chrome()
    work = tempfile.mkdtemp(prefix="dash_stale_")
    try:
        path = os.path.join(work, "page.html")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(page)
        out = os.path.join(work, "out.html")
        prof = tempfile.mkdtemp(prefix="prof_", dir=work)
        cmd = responsive_probe.chrome_argv(chrome) + [
               "--headless=new", "--disable-gpu", "--no-first-run",
               "--no-default-browser-check", "--allow-file-access-from-files",
               "--user-data-dir=" + prof, "--virtual-time-budget=9000",
               "--dump-dom", "file://" + path]
        with open(out, "w") as fo, open(os.devnull, "w") as fe:
            proc = subprocess.Popen(cmd, stdout=fo, stderr=fe)
            t0 = time.time()
            try:
                while time.time() - t0 < timeout:
                    time.sleep(0.3)
                    with open(out, encoding="utf-8", errors="replace") as fh:
                        if "</html>" in fh.read() or proc.poll() is not None:
                            break
            finally:
                if proc.poll() is None:
                    proc.kill()
                proc.wait()
        with open(out, encoding="utf-8", errors="replace") as fh:
            text = fh.read()
        m = re.search(r'<pre id="r">(.*?)</pre>', text, re.S)
        assert m, "the probe reported nothing: %r" % text[-300:]
        return json.loads(html.unescape(m.group(1)))
    finally:
        shutil.rmtree(work, ignore_errors=True)
