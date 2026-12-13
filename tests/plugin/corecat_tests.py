"""corecat's own server tests that use its stand-in for tabcat (tests/plugins/tabcat_like.py), run with tabcat's real plugin in its place:
what the stand-in was checked to do, the plugin does. Run: uv run python tests/plugin/corecat_tests.py [test_migrate test_api ...]
(corecat's tests from its folder beside tabcat's, at the release pinned; corecat itself the release installed; each test in a process
of its own, as corecat runs them)"""
import os, pathlib, runpy, subprocess, sys

CORECAT = pathlib.Path(__file__).resolve().parents[3] / 'corecat' / 'server'
TESTS = ['test_migrate', 'test_api', 'test_connect']  # (test_bus: the stand-in answers 'open' on the server; tabcat's extension does)

if len(sys.argv) == 3 and sys.argv[1] == '--one':
    sys.path[:0] = [str(CORECAT / 'tests')]  # (its tests only: corecat itself is the release installed)
    import plugins  # noqa: E402  (corecat's stand-ins' package)
    import tabcat_server.plugin as real  # noqa: E402
    sys.modules['plugins.tabcat_like'] = real
    plugins.tabcat_like = real
    os.chdir(CORECAT)
    sys.argv = [str(CORECAT / 'tests' / f'{sys.argv[2]}.py')]
    runpy.run_path(sys.argv[0], run_name='__main__')
else:
    failed = [t for t in (sys.argv[1:] or TESTS)
              if subprocess.run([sys.executable, __file__, '--one', t]).returncode != 0]
    print('all passed' if not failed else f'failed: {" ".join(failed)}')
    sys.exit(1 if failed else 0)
