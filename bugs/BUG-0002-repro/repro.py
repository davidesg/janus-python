"""BUG-0002: janus's MCP server announces the version of the mcp library
(serverInfo.version = 1.30.0) instead of its own. Found by the use test of
atsw (art-python docs/ESTUDIO-prueba-de-uso.md §3, finding 1).

    python3 bugs/BUG-0002-repro/repro.py      Exits 1 while open.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "src"))
import janus_tseries                    # noqa: E402
from janus_tseries import mcp_server    # noqa: E402

v = mcp_server.mcp._mcp_server.create_initialization_options().server_version
print(f"serverInfo.version = {v}; janus_tseries.__version__ = {janus_tseries.__version__}")
sys.exit(0 if v == janus_tseries.__version__ else 1)
