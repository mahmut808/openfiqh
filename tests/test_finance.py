import pytest

from openfiqh import IslamicFinance

F = IslamicFinance()


def test_mudarabah_profit_is_shared_and_loss_is_the_capitals():
    assert F.mudarabah_split(1000, 60) == {"investor_share": 600.0, "entrepreneur_share": 400.0}
    assert F.mudarabah_split(-1000, 60) == {"investor_share": -1000, "entrepreneur_share": 0.0}
    assert F.mudarabah_split(0, 60) == {"investor_share": 0.0, "entrepreneur_share": 0.0}


@pytest.mark.parametrize("cost,rate,months", [(50000, 12, 12), (100000, 18, 12), (0.07, 0, 12), (999.99, 7.5, 7), (10, 0, 1)])
def test_installments_add_up_to_the_price(cost, rate, months):
    p = F.murabaha_plan(cost, rate, months)
    assert p["last_installment"] >= 0
    assert round(p["monthly_installment"] * (months - 1) + p["last_installment"], 2) == p["total_price"]


@pytest.mark.parametrize("args", [(0, 10, 12), (-5, 10, 12), (float("nan"), 10, 12), (100, -1, 12), (100, 10, 0), (100, 10, 1.5)])
def test_murabaha_refuses_bad_input(args):
    with pytest.raises(ValueError):
        F.murabaha_plan(*args)


@pytest.mark.parametrize("args", [(1000, 150), (1000, -1), (1000, float("nan")), (float("inf"), 50)])
def test_mudarabah_refuses_bad_input(args):
    with pytest.raises(ValueError):
        F.mudarabah_split(*args)
