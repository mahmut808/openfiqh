from openfiqh import OpenFiqh, ZakatCalculator, IslamicFinance


def test_schools_and_multilingual():
    for lang in ("tr", "en", "ar"):
        client = OpenFiqh(lang=lang)
        schools = client.get_schools()
        assert len(schools) == 4
        assert {s["id"] for s in schools} == {"hanafi", "maliki", "shafii", "hanbali"}
        assert len(client.list_topics()) == 92
        assert len(client.search("")) == 313


def test_all_topics_and_evidence_integrity():
    client = OpenFiqh(lang="tr")
    missing_ev = []
    for t in client.list_topics():
        topic_data = client.get_topic(t["id"])
        for q in topic_data["questions"]:
            for ev_id in q.get("evidence", []):
                ev = client.get_evidence(ev_id)
                if ev.get("found") is False:
                    missing_ev.append((t["id"], q["id"], ev_id))
    assert missing_ev == []


def test_compare_and_search():
    client = OpenFiqh(lang="tr")
    cmp_res = client.compare("wudu.obligatory", "niyya")
    assert cmp_res["consensus"] is False
    assert "hanafi" in cmp_res["positions"]
    hits = client.search("abdest")
    assert len(hits) > 0


def test_islamic_finance_module():
    zakat = ZakatCalculator("hanafi").calculate(cash=300000, gold_price_per_gram=3000)
    assert zakat["eligible"] is True
    assert zakat["zakat_due"] == 7500.0

    fin = IslamicFinance()
    plan = fin.murabaha_plan(cost=100000, profit_rate=18, months=12)
    assert plan["monthly_installment"] == 9833.33
    assert len(fin.list_contracts()) == 7
