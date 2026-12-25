"""core/ fiqhboard'dan alındı: hiçbir modül fiqhboard kurulu olmasını istememeli, paket içi yollar var olmalı."""

import importlib
import json
import pkgutil
import sys

import pytest

import openfiqh.core
from openfiqh import OpenFiqh

MODULES = [m.name for m in pkgutil.iter_modules(openfiqh.core.__path__)]


@pytest.fixture(autouse=True)
def own_data_dir(tmp_path, monkeypatch):
    monkeypatch.setenv("OPENFIQH_DATA_DIR", str(tmp_path / "userdata"))


@pytest.mark.parametrize("name", MODULES)
def test_core_modules_open_without_fiqhboard(name, monkeypatch):
    monkeypatch.setitem(sys.modules, "fiqhboard", None)     # import fiqhboard -> ImportError
    monkeypatch.delitem(sys.modules, f"openfiqh.core.{name}", raising=False)
    importlib.import_module(f"openfiqh.core.{name}")


def test_bundled_data_and_catalogs_are_found():
    from openfiqh.core import data, i18n

    assert data.data_folder() == data.DATA_DIR and data.DATA_DIR.is_dir()
    assert len(data.load().topics) == 92
    assert i18n.I18N_DIR.is_dir() and i18n.coverage("tr") == 1.0


def test_every_data_file_opens():
    from openfiqh.core.data import DATA_DIR

    files = list(DATA_DIR.rglob("*.json"))
    assert files
    for f in files:
        assert json.loads(f.read_text(encoding="utf-8")), f


@pytest.mark.parametrize("school", ["general", "hanafi", "maliki", "shafii", "hanbali"])
def test_get_term_reads_every_dictionary(school):
    from openfiqh.core.data import DATA_DIR

    raw = json.loads((DATA_DIR / "terms" / f"{school}.json").read_text(encoding="utf-8"))
    for term in raw if school == "general" else raw["terms"]:
        got = OpenFiqh("tr").get_term(term["id"], school)
        assert got["definition"] == term["def"]["tr"] and got["arabic"]


def test_get_term_unknown():
    assert OpenFiqh().get_term("yok")["found"] is False
    with pytest.raises(ValueError):
        OpenFiqh().get_term("fard", "../catalog")


def test_get_evidence_returns_the_stored_fields():
    from openfiqh.core.data import DATA_DIR

    for ev in json.loads((DATA_DIR / "evidence.json").read_text(encoding="utf-8")):
        got = OpenFiqh("tr").get_evidence(ev["id"])
        assert got["type"] == ev["kind"] and got["arabic"] == ev.get("ar")
