"""README'deki sayılar ve Python örnekleri paketle uyuşmalı."""

import inspect
import json
import re
from pathlib import Path

import pytest

from openfiqh import OpenFiqh

README = (Path(__file__).parent.parent / "README.md").read_text(encoding="utf-8")
EXAMPLES = re.findall(r"^~~~python\n(.*?)^~~~$", README, re.M | re.S)


@pytest.mark.parametrize("code", EXAMPLES)
def test_examples_run(code):
    exec(compile(code, "README.md", "exec"), {})


def test_quick_start_prints_what_the_readme_shows(capsys):
    exec(compile(EXAMPLES[0], "README.md", "exec"), {})
    shown = re.search(r"^~~~text\n(.*?)^~~~$", README, re.M | re.S).group(1)
    assert capsys.readouterr().out == shown


def test_results_in_comments():
    from openfiqh import IslamicFinance, ZakatCalculator

    zakat = ZakatCalculator("hanafi").calculate(cash=300_000, gold_grams=20, debts=50_000, gold_price_per_gram=3_000)
    plan = IslamicFinance().murabaha_plan(50_000, 12, 12)
    assert f"# {zakat['eligible']} {zakat['zakat_due']}\n" in README
    assert f"# {plan['total_price']} {plan['monthly_installment']} {plan['last_installment']}\n" in README


def test_counts():
    client = OpenFiqh("en")
    topics = client.list_topics()
    questions = sum(t["question_count"] for t in topics)
    assert f"| {len(topics)} | {questions} | {questions * 4:,} | {len(client._evidence)} |" in README


def test_topic_path_is_in_the_chosen_language():
    paths = {lang: OpenFiqh(lang).list_topics()[0]["path"] for lang in ("en", "tr", "ar")}
    assert all(p and p != ["en", "tr", "ar"] for p in paths.values())
    assert paths["en"] != paths["tr"] != paths["ar"]


def test_rules_table():
    from openfiqh import ZakatCalculator as Z

    schools = ("hanafi", "maliki", "shafii", "hanbali")
    joined = {"value": "by value", "parts": "by proportion", None: "no"}
    rows = {
        "Debts are deducted": ["yes" if Z.DEBT_REDUCES[s] else "no" for s in schools],
        "Gold and silver are joined": [joined[Z.COMBINES[s]] for s in schools],
        "Gold nisab": [f"{Z.NISAB_GOLD[s]:g} g" for s in schools],
        "Silver nisab": [f"{Z.NISAB_SILVER[s]:g} g" for s in schools],
    }
    for name, cells in rows.items():
        assert f"| {name} | {' | '.join(cells)} |" in README


def test_api_table_has_the_real_signatures():
    def shown(function):
        params = [p for p in inspect.signature(function).parameters.values() if p.name != "self"]
        return ", ".join(p.name if p.default is p.empty else f"{p.name}={json.dumps(p.default).replace('null', 'None')}"
                         for p in params)

    assert f"`OpenFiqh({shown(OpenFiqh.__init__)})`" in README
    for name, function in inspect.getmembers(OpenFiqh, inspect.isfunction):
        if not name.startswith("_"):
            assert f"| `.{name}({shown(function)})` |" in README


def test_zakat_table_names_every_argument():
    from openfiqh import ZakatCalculator

    table = README.split("| Argument |", 1)[1].split("| Default rule |", 1)[0]
    for name in list(inspect.signature(ZakatCalculator.calculate).parameters)[1:]:
        assert f"`{name}`" in table


def test_sources_table_names_exactly_the_cited_works():
    client = OpenFiqh("en")
    works = {(s["author"], s["title"]) for t in client.list_topics() for q in client.get_topic(t["id"])["questions"]
             for p in q["positions"].values() for s in p["sources"]}
    table = README.split("| Works cited for the positions |", 1)[1].split("The passages are", 1)[0]
    assert {title for _, title in works} == set(re.findall(r"[*]([^*]+)[*]", table))
    assert table.count(", *") == len(works)


def test_topic_keys_and_errors():
    client = OpenFiqh("en")
    assert {"id", "title", "section", "path", "question_count"} <= set(client.list_topics()[0])
    for call in (lambda: client.get_topic("x"), lambda: client.compare("wudu.obligatory", "x")):
        with pytest.raises(KeyError):
            call()
    for call in (lambda: OpenFiqh("xx"), lambda: client.get_term("fard", "x")):
        with pytest.raises(ValueError):
            call()
    assert client.get_term("x")["found"] is False and client.get_evidence("x")["found"] is False
