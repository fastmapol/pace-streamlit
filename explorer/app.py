"""Legacy launch shim."""
import runpy,sys
from pathlib import Path
p=Path(__file__).resolve().parents[1]/"apps/narwhal"
sys.path.insert(0,str(p))
runpy.run_path(str(p/"app.py"),run_name="__main__")
