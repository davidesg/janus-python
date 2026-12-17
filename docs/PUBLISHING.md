# Publishing janus-tseries

By CI with trusted publishing (OIDC), as the rest of the suite
(`art-python/docs/PUBLISHING.md`, which holds the map, the order and the
checklist; this page is what is janus's own).

| package | workflow | tag |
|---|---|---|
| janus-tseries | `.github/workflows/publish.yml` | `v*` |

**Order.** janus depends on no package of the suite: it reads the files the
engines write. It is published after sima-tseries and before the meta-package:
`fue → pyfug → drvarma → drvec → art-tseries → drtran → sima-tseries →
janus-tseries → atsw`. The extra `sheets` asks for fue and pyfug, and the
smoke test does not install it.

**The first release is 0.2.0.** 0.1.0 (30 Nov 2026) was never published: it
was the version run in before the repository was opened.

**Validate without publishing.** `gh workflow run publish.yml --ref <branch>`
builds the sdist and the wheel, checks what the sdist carries (no `bugs/`, no
`TODO.md`, no personal path), installs the wheel with `[mcp]` in a clean
environment, lists the tools and runs the battery against the installed
package. The publish job only runs on a `v*` tag.

**Before tagging.**
1. `python -m pytest -q`.
2. `python3 tools/gen_tools_md.py janus_tseries.mcp_server janus docs/TOOLS.md`
   (a test fails while the page is not the docstrings).
3. The version in `pyproject.toml` and in `src/janus_tseries/__init__.py`,
   and the CHANGELOG entry with its date.
4. The references of the C in `tests/data/` are those of the engines of the
   release: they are files written by fue, fuf, drtran, drvarma and drvec,
   and a change in what an engine writes asks for them again.
5. PyPI: a trusted publisher for the repository `davidesg/janus-python`,
   workflow `publish.yml`, environment `pypi`; for the first release it is a
   *pending* publisher (the project does not exist yet), and the repository
   needs an environment called `pypi`.
6. `gh workflow run publish.yml`, green. Then the tag.

**After.** The floor of `janus-tseries` in `atsw-suite/pyproject.toml`
(art-python) and the preflight of atsw, as its page says.
