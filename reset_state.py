from pathlib import Path
import shutil

state = Path("state")

if state.exists():
    shutil.rmtree(state)

state.mkdir()
(state / "runs").mkdir()
(state / "artifacts").mkdir()

print("State reset complete")
