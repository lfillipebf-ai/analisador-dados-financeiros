import json
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent
NOTEBOOK_FILE = BASE_DIR / "notebooks" / "analise_financeira.ipynb"


def test_notebook_tem_formato_valido_e_codigo_compilavel():
    notebook = json.loads(NOTEBOOK_FILE.read_text(encoding="utf-8"))

    assert notebook["nbformat"] == 4
    assert notebook["cells"]

    for indice, celula in enumerate(notebook["cells"]):
        if celula["cell_type"] == "code":
            codigo = "".join(celula["source"])
            compile(codigo, f"notebook-cell-{indice}", "exec")
