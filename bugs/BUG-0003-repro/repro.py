"""BUG-0003: without $JANUS_FUF, janus looks only for a program `fuf`, and a
pip installation has the port `fuf-py`: "fuf not found". Found by the use
test of atsw (art-python docs/ESTUDIO-prueba-de-uso.md §7, finding 5).

A PATH holding only `fuf-py` (a link to the one installed), no `fuf`.

    python3 bugs/BUG-0003-repro/repro.py      Exits 1 while open.
"""
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "src"))
from janus_tseries import cycle    # noqa: E402

real = shutil.which("fuf-py")
if not real:
    print("fuf-py is not installed (pip install fue): cannot reproduce")
    sys.exit(2)
d = tempfile.mkdtemp()
name = "fuf-py" + (".exe" if os.name == "nt" and real.lower().endswith(".exe") else "")
try:
    os.symlink(real, os.path.join(d, name))
except OSError:
    shutil.copy(real, os.path.join(d, name))
os.environ.pop("JANUS_FUF", None)
os.environ["PATH"] = d
if hasattr(cycle, "_which"):
    # the fix also looks beside this Python's scripts, which may hold a fuf
    # of their own: here, only the PATH
    cycle._which = shutil.which
try:
    found = cycle.find_fuf()
    print(f"find_fuf() = {found}")
    sys.exit(0)
except ValueError as e:
    print(f"find_fuf(): {e}")
    sys.exit(1)
