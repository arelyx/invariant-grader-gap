"""Run a repo script (run_cheap.py / run_full.py) unchanged, but with temp files in this folder.
usage: python run_repo_script.py <script.py> args..."""
import sys, runpy, time
import common  # sets paths.TMP to ./tmp
script = sys.argv[1]
sys.argv = [script] + sys.argv[2:]
t0 = time.time()
runpy.run_path(str(common.REPO / "src" / script), run_name="__main__")
print(f"wall seconds {time.time()-t0:.0f}", flush=True)
