"""tabcat 2.0's whole suite, the one runner (run it before a push): the typecheck and the build, the plugin's tests with corecat's server,
then the extension's and the dashboard's browser tests, several at once, each on ports of its own (the harness builds once, under a
lock, and serves each port its own copy).

    uv run python tests/all.py                  # everything
    uv run python tests/all.py web/test_drag    # some: their paths under tests/ (no .py)
    TABCAT_TEST_JOBS=2 uv run python tests/all.py

(Ports from 8800 up, four each: 8765 is another app's. The 1.x tests, tests/test_*.py with tests/run.py, are not part of this.)"""
import concurrent.futures as cf, os, pathlib, subprocess, sys, time

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
ENV = {**os.environ, 'PATH': f"{ROOT / '.venv' / 'bin'}:{os.environ['PATH']}"}
ENV.pop('DISPLAY', None)  # (a stale X display leaves Chromium drawing nothing)
JOBS = int(os.environ.get('TABCAT_TEST_JOBS', 4))
BASE = int(os.environ.get('TABCAT_TEST_BASE_PORT', 8800))

browser = sorted(f'{d}/{f.stem}' for d in ('extension', 'web') for f in (HERE / d).glob('test_*.py'))
picked = sys.argv[1:]
failed = []


def run(name, cmd, cwd=ROOT, env=ENV):
    t0 = time.time()
    r = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True)
    ok = r.returncode == 0
    print(f"{'ok  ' if ok else 'FAIL'} {name} ({time.time() - t0:.0f}s)", flush=True)
    if not ok:
        failed.append(name)
        out = (r.stdout + r.stderr).strip().splitlines()
        print('\n'.join('     ' + line for line in [x for x in out if x.startswith('FAIL')][:20] or out[-25:]), flush=True)
    return ok


if not picked:
    run('typecheck', ['npm', 'run', 'typecheck'])
    run('build', ['npm', 'run', 'build'])
    run('plugin (corecat server tests with the tabcat plugin)', [sys.executable, str(HERE / 'plugin' / 'corecat_tests.py')])
    run('plugin tools', [sys.executable, str(HERE / 'plugin' / 'test_tools.py')])

tests = [t for t in browser if not picked or t in picked]
# (one build first, so the parallel ones find it made)
if tests:
    first, rest = tests[0], tests[1:]
    port = lambda i: str(BASE + 4 * i)  # (four each: the harness takes PORT and PORT+1, the sync tests' server and hub PORT+2 and PORT+3)
    run(first, [sys.executable, str(HERE / f'{first}.py')], env={**ENV, 'TABCAT_TEST_PORT': port(0)})
    import queue
    free = queue.Queue()
    for i in range(JOBS): free.put(port(i + 1))

    def one(name):
        at = free.get()
        try: return run(name, [sys.executable, str(HERE / f'{name}.py')], env={**ENV, 'TABCAT_TEST_PORT': at})
        finally: free.put(at)
    with cf.ThreadPoolExecutor(JOBS) as pool:
        list(pool.map(one, rest))

print('all passed' if not failed else f"failed: {' '.join(failed)}")
sys.exit(1 if failed else 0)
