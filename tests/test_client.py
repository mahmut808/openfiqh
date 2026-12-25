from openfiqh import OpenFiqh


def test_schools_loaded():
    client = OpenFiqh(lang="tr")
    schools = client.get_schools()
    assert isinstance(schools, list)
    assert len(schools) >= 4
    assert {s["id"] for s in schools} >= {"hanafi", "maliki", "shafii", "hanbali"}


def test_missing_evidence_and_empty_search():
    client = OpenFiqh(lang="en")
    ev = client.get_evidence("__nonexistent__")
    assert ev["found"] is False
    assert client.search("") == []


def test_all_topics_and_evidence_integrity():
    client = OpenFiqh(lang="tr")
    topics = client.list_topics()
    assert len(topics) == 91

    missing_ev = []
    for t in topics:
        topic_data = client.get_topic(t["id"])
        assert isinstance(topic_data.get("questions"), list)
        for q in topic_data["questions"]:
            for ev_id in q.get("evidence", []):
                if not client.get_evidence(ev_id).get("found"):
                    missing_ev.append((t["id"], q["id"], ev_id))

    assert missing_ev == []


def test_known_evidence_compare_and_search():
    client = OpenFiqh(lang="tr")

    ev = client.get_evidence("quran:5:6")
    assert ev["found"] is True
    assert ev["arabic"]

    first_topic = client.list_topics()[0]
    topic_data = client.get_topic(first_topic["id"])
    assert topic_data["questions"]

    qid = topic_data["questions"][0]["id"]
    cmp_res = client.compare(first_topic["id"], qid)
    assert isinstance(cmp_res["consensus"], bool)
    assert isinstance(cmp_res["positions"], dict)

    hits = client.search("abdest")
    assert isinstance(hits, list)
