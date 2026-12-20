import pytest

from app.noyau import conversation as conv_mod


@pytest.fixture(autouse=True)
def vider_la_file_du_modele(monkeypatch):
    """Aucun appel d'un test ne doit survivre au faux modèle de ce test."""
    yield
    conv_mod._file_ia.submit(lambda: None).result()
