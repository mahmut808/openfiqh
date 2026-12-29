import re

import pytest

from openfiqh import OpenFiqh

client = OpenFiqh("tr")
ALL = client.search_fatwas("")


def test_every_fatwa_is_complete_and_sourced():
    assert len(ALL) == len({f["id"] for f in ALL}) == 985
    for f in ALL:
        assert f["question"] and f["category"] and f["subcategory"]
        assert "answer" not in f   # the full text stays on the Board's site
        assert f["short_answer"] is None or f["short_answer"].strip()
        assert re.fullmatch(r"\d{4}-\d\d-\d\d", f["date"])
        assert f["url"].startswith("https://kurul.diyanet.gov.tr/") and f["url"].endswith(f["id"])
        assert "Diyanet" in f["source"]


def test_categories_count_every_fatwa():
    categories = client.list_fatwa_categories()
    assert sum(c["count"] for c in categories) == 985
    for c in categories:
        assert len(client.search_fatwas("", category=c["category"])) == c["count"] == sum(c["subcategories"].values())


def test_search_ignores_case_and_accents_and_puts_questions_first():
    hits = client.search_fatwas("KIDEM tazminati")
    assert hits[0]["question"] == "Kıdem tazminatını almak caiz midir?"
    assert client.search_fatwas("kıdem", category="Oruç") == []
    assert client.search_fatwas("yokböylebirkelime") == []


def test_get_fatwa_returns_a_copy_and_rejects_unknown_ids():
    fatwa = client.get_fatwa(ALL[0]["id"])
    fatwa["question"] = ""
    assert client.get_fatwa(ALL[0]["id"])["question"]
    with pytest.raises(KeyError):
        client.get_fatwa("x")


def test_a_data_folder_without_fatwas_still_works(tmp_path):
    assert OpenFiqh("tr", data_dir=str(tmp_path)).search_fatwas("") == []
