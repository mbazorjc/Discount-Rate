"""Rebuild every table in ../results and both figures in ../figures: python run_all.py"""

import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
for script in ["test_model.py", *sorted(p.name for p in HERE.glob("0*.py"))]:
    print(f"\n==== {script}", flush=True)
    subprocess.run([sys.executable, str(HERE / script)], check=True, cwd=HERE, env={**os.environ, "PYTHONPATH": str(HERE)})
