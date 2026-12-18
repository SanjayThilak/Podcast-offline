"""Run a hidden Tk smoke test in a disposable ICM review folder."""
import json
from pathlib import Path
import subprocess as sp
import sys
import tempfile
import time
from layout import paths

tools = Path(__file__).resolve().parent
child = """
import runpy, sys, tkinter
from pathlib import Path
sys.path.insert(0,str(Path(sys.argv[2]).parent))
init = tkinter.Tk.__init__
def hidden(self):
    init(self)
    self.withdraw()
    (Path(sys.argv[1])/'ready').touch()
tkinter.Tk.__init__ = hidden
runpy.run_path(sys.argv[2])
"""

with tempfile.TemporaryDirectory(dir=paths['review']) as name:
    base = Path(name)
    ready = base / 'ready'
    def write(phase):
        (base/'progress.json').write_text(json.dumps(dict(phase=phase, title='Test')))
    def start():
        return sp.Popen([sys.executable, '-c', child, base, tools/'dashboard.py'])
    for finish in ('Exported | success', 'Draft ready'):
        write('Stopped: simulated failure')
        one = start()
        try:
            for _ in range(100):
                if ready.exists():
                    break
                time.sleep(.1)
            assert ready.exists()
            ready.unlink()
            write('Preparing input')
            two = start()
            try:
                assert two.wait(timeout=6) == 0 and not ready.exists() and one.poll() is None
            finally:
                if two.poll() is None:
                    two.kill()
                    two.wait()
            write(finish)
            assert one.wait(timeout=6) == 0
        finally:
            if one.poll() is None:
                one.kill()
                one.wait()
print('PASS: duplicate suppressed, retry reused window, auto-close and reopen')
