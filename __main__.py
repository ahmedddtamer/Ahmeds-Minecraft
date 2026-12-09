import sys
import os
import zipfile
import tempfile
from pathlib import Path
import importlib.util

if __name__ == '__main__':
    pyz_path = Path(sys.argv[0])
    if str(pyz_path).endswith("pyz"):
        temp_dir = Path(tempfile.mkdtemp(prefix="SIMPLECODE_"))

        with zipfile.ZipFile(pyz_path) as z:
            z.extractall(temp_dir)

        runFile = os.path.join(temp_dir, "game.py")
        if os.path.isfile(runFile):
            spec = importlib.util.spec_from_file_location("game", runFile)
            game = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(game)
            os.chdir(temp_dir)
            game.App().run(temp_dir)
        else:
            print("GAME MAIN FILE NOT FOUND")
    else:
        os.chdir(Path(__file__).resolve().parent)
        from game import App
        App().run()