import pytest
from openfiqh import CropZakat as C

SCHOOLS = ("hanafi", "maliki", "shafii", "hanbali")

@pytest.mark.parametrize("school", SCHOOLS)
def test_pure_rates(school):
    assert C(school).calculate(1000)["zakat_kg"] == 100.0
    assert C(school).calculate(1000, irrigated_share=1)["zakat_kg"] == 50.0

def test_mixed_watering_differs_by_school():
    assert [C(s).calculate(1000, 0.5)["zakat_kg"] for s in SCHOOLS] == [50.0, 75.0, 75.0, 75.0]
    assert [C(s).calculate(1000, 0.8)["zakat_kg"] for s in SCHOOLS] == [50.0, 60.0, 60.0, 50.0]
    assert [C(s).calculate(1000, 0.2)["zakat_kg"] for s in SCHOOLS] == [100.0, 90.0, 90.0, 100.0]

def test_nisab_and_vegetables():
    assert C("maliki").calculate(652)["zakat_kg"] == 0 and C("maliki").calculate(653)["eligible"]
    assert C("hanafi").calculate(10)["zakat_kg"] == 1.0
    assert not C("hanbali").calculate(5000, vegetable=True)["eligible"]
    assert C("hanafi").calculate(100, vegetable=True)["eligible"]
    assert not C("hanafi").calculate(0)["eligible"]

@pytest.mark.parametrize("a", [(-1,), (float("nan"),), (10, 2), (10, float("nan"))])
def test_bad(a):
    with pytest.raises(ValueError):
        C().calculate(*a)
