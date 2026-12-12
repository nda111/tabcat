"""All of the extension's tests, one after another (each its own browser): uv run python tests/extension/run.py [test_bridge ...]"""
import pathlib, subprocess, sys

HERE = pathlib.Path(__file__).resolve().parent
names = sys.argv[1:] or sorted(f.stem for f in HERE.glob('test_*.py'))
failed = [n for n in names if subprocess.run([sys.executable, str(HERE / f'{n}.py')]).returncode]
print('all passed' if not failed else f'failed: {" ".join(failed)}')
sys.exit(1 if failed else 0)
