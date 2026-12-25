import pytest

from openfiqh import OpenFiqh, ZakatCalculator as Z

P = {"gold_price_per_gram": 3000, "silver_price_per_gram": 35}
SCHOOLS = ("hanafi", "maliki", "shafii", "hanbali")


@pytest.mark.parametrize("school", SCHOOLS)
def test_silver_has_its_own_nisab(school):
    assert Z(school).calculate(silver_grams=5000, **P)["zakat_due"] == 4375.0
    assert Z(school).calculate(silver_grams=560, **P)["eligible"] is False
    assert Z(school).calculate(silver_grams=Z.NISAB_SILVER[school], **P)["eligible"] is True


def test_debt_follows_the_school():
    a = dict(cash=400000, debts=300000, **P)
    assert Z("shafii").calculate(**a)["zakat_due"] == 10000.0
    assert Z("shafii").calculate(debt_reduces=True, **a)["zakat_due"] == 0.0
    for school in ("hanafi", "maliki", "hanbali"):
        assert Z(school).calculate(**a)["zakat_due"] == 0.0


def test_joining_gold_and_silver_follows_the_school():
    half = dict(gold_grams=42.5, silver_grams=297.5, **P)
    assert Z("maliki").calculate(**half)["eligible"] is True
    assert Z("hanbali").calculate(**half)["eligible"] is True
    assert Z("shafii").calculate(**half)["eligible"] is False
    only_gold = Z("shafii").calculate(gold_grams=100, silver_grams=100, **P)
    assert only_gold["zakatable_wealth"] == 300000


def test_the_rules_agree_with_the_bundled_data():
    for school in SCHOOLS:
        topic = {q["id"]: q["positions"][school]["answer_id"] for q in OpenFiqh("tr").get_topic("zakat.wealth")["questions"]}
        assert Z.DEBT_REDUCES[school] == (topic["debt"] == "cancels")
        assert bool(Z.COMBINES[school]) == (topic["gold_silver"] == "yes")


def test_silver_measure_and_debt_taken_from_metals():
    assert Z().calculate(cash=20000, nisab="silver", silver_price_per_gram=35)["eligible"] is True
    r = Z().calculate(gold_grams=100, debts=60000, **P)
    assert r["net_wealth"] == 240000 and r["eligible"] is False
    assert Z().calculate(cash=100, debts=500, **P)["net_wealth"] == 0


def test_the_lower_nisab_can_be_chosen():
    r = Z().calculate(cash=20000, nisab="lower", **P)
    assert r["eligible"] is True and r["nisab_basis"] == "silver" and r["zakat_due"] == 500.0
    assert Z().calculate(cash=20000, **P)["eligible"] is False
    dear = Z().calculate(cash=20000, nisab="lower", gold_price_per_gram=100, silver_price_per_gram=35)
    assert dear["nisab_basis"] == "gold"


def test_joining_can_be_chosen():
    half = dict(cash=127500, gold_grams=42.5, **P)
    assert Z("shafii").calculate(**half)["eligible"] is False
    assert Z("shafii").calculate(combine=True, **half)["zakat_due"] == 6375.0
    assert Z("hanafi").calculate(combine=False, **half)["eligible"] is False


@pytest.mark.parametrize("bad", [
    {"cash": 1}, {"cash": -1, **P}, {"cash": float("nan"), **P}, {"nisab": "x", **P},
    {"gold_price_per_gram": 0}, {"silver_grams": 5, "gold_price_per_gram": 3000},
    {"nisab": "lower", "gold_price_per_gram": 3000},
])
def test_bad_input_is_refused(bad):
    with pytest.raises(ValueError):
        Z().calculate(**bad)


def test_search_ignores_case_and_accents():
    client = OpenFiqh("tr")
    assert len(client.search("zekat")) == len(client.search("zekât")) > 0
    assert len(client.search("İmam")) == len(client.search("imam")) == len(client.search("IMAM")) > 0
