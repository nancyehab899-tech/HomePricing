"""Load the project's tagged notebook cells as Python modules."""

import importlib.abc
import importlib.util
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]


class NotebookLoader(importlib.abc.Loader):
    def __init__(self, path):
        self.path = path

    def create_module(self, spec):
        return None

    def get_code(self, fullname):
        book = json.loads(self.path.read_text(encoding="utf-8"))
        cells = [
            "".join(cell["source"])
            for cell in book["cells"]
            if cell["cell_type"] == "code" and cell.get("metadata", {}).get("project_runtime")
        ]
        if not cells:
            raise ImportError(f"No runtime cells found in {self.path.name}")
        preamble = (
            "from pathlib import Path as _RuntimePath\n"
            "PROJECT_ROOT = _RuntimePath(__file__).resolve().parents[1]\n"
            "_IN_NOTEBOOK = False\n"
            f"__doc__ = {book.get('metadata', {}).get('project_module_doc')!r}\n"
        )
        return compile(preamble + "\n\n".join(cells), str(self.path), "exec")

    def exec_module(self, module):
        exec(self.get_code(module.__name__), module.__dict__)


class NotebookFinder(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if not fullname.startswith("src.") or fullname.count(".") != 1:
            return None
        name = fullname.split(".")[1]
        notebook = ROOT / "src" / f"{name}.ipynb"
        if not notebook.is_file():
            return None
        return importlib.util.spec_from_file_location(
            fullname, notebook, loader=NotebookLoader(notebook)
        )


def install():
    if not any(isinstance(finder, NotebookFinder) for finder in sys.meta_path):
        sys.meta_path.insert(0, NotebookFinder())
