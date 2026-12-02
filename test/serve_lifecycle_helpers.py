"""Helpers of ``test/test_serve_lifecycle.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_serve_lifecycle`` takes
them back by name."""
import json
import os
import signal
import subprocess
import sys
import warnings
_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)
sys.path.insert(0, _ROOT)
sys.path.insert(0, _HERE)
import dash_render as dr  # noqa: E402
from conftest import make_data_json  # noqa: E402
from serve_launcher_helpers import _DF, _SPEC  # noqa: E402


def _kill_listeners(port):
    """Kill whatever listens on *port*; quiet when lsof is absent."""
    try:
        out = subprocess.run(
            ["lsof", "-t", "-iTCP:%d" % port, "-sTCP:LISTEN"],
            capture_output=True, text=True, timeout=10).stdout
    except (OSError, subprocess.SubprocessError):
        return
    for tok in out.split():
        try:
            os.kill(int(tok), signal.SIGKILL)
        except (ValueError, OSError):
            pass


def _built_app(tmp_path, name="app.py"):
    sp = tmp_path / "spec_in.json"
    dp = tmp_path / "data_in.json"
    sp.write_text(json.dumps(_SPEC))
    dp.write_text(json.dumps(make_data_json(_DF)))
    out = str(tmp_path / name)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        dr.ServerAppBuilder(str(sp), str(dp)).build(out)
    return out
