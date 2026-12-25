"""README'deki sayılar ve Python örnekleri paketle uyuşmalı."""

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
