import pytest

from openfiqh import OpenFiqh
from openfiqh.cli import main, rank

FATWAS = OpenFiqh("tr").search_fatwas("")


@pytest.mark.parametrize("query, expected", [
    ("iğne orucu bozar mı", "iğne"),
    ("kıdem tazminatı almak caiz mi", "Kıdem tazminatını"),
    ("BORCLU olarak olen kimsenin borcu", "Borçlu olarak ölen"),
])
def test_a_natural_question_finds_the_fatwa(query, expected):
    assert expected in rank(query, FATWAS)[0][1]["question"]


@pytest.mark.parametrize("query", ["", "nasıl bir şey", "kuantum bilgisayar programlama", "araba lastiği değiştirme"])
def test_an_unrelated_question_finds_nothing(query):
    assert rank(query, FATWAS) == []


def test_one_question_on_the_command_line(capsys):
    assert main(["kıdem", "tazminatı"]) == 0
    out = capsys.readouterr().out
    assert "Bulunan soru:" in out and "https://kurul.diyanet.gov.tr/" in out


def test_interactive_mode_picks_by_number_and_leaves_on_empty_line(monkeypatch, capsys):
    lines = iter(["oruç", "1", "yokböylebirkelime", ""])
    monkeypatch.setattr("builtins.input", lambda _: next(lines))
    assert main([]) == 0
    out = capsys.readouterr().out
    assert out.count("Bulunan soru:") == 2 and "bulunamadı" in out


def test_a_partial_match_is_announced(capsys):
    main(["zekat", "kimlere", "verilir"])
    assert "DİKKAT: tam eşleşme değil" in capsys.readouterr().out
    main(["cuma", "namazı", "kaç", "rekat"])
    assert "DİKKAT" not in capsys.readouterr().out
