"""RikeTranslator."""
__version__ = "3.5.1"

import os
import sys
from pathlib import Path


def _add_cuda_dlls() -> None:
    """Deixa as DLLs da NVIDIA instaladas pelo pip visíveis."""
    if sys.platform != "win32":
        return
    for folder in Path(sys.prefix, "Lib", "site-packages", "nvidia").glob("*/bin"):
        os.environ["PATH"] = f"{folder}{os.pathsep}{os.environ.get('PATH', '')}"
        os.add_dll_directory(str(folder))


_add_cuda_dlls()
