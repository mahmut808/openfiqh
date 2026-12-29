import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from .core.normalize import normalize

class OpenFiqh:
    """
    Geliştiriciler için Mukayeseli Fıkıh ve İslam Hukuku SDK İstemcisi.
    Dört Sünni mezhebin (Hanefi, Maliki, Şafii, Hanbeli) görüşlerini,
    delillerini ve kaynaklarını programatik olarak sorgular.
    """

    def __init__(self, lang: str = "tr", data_dir: Optional[str] = None):
        if lang not in ("tr", "en", "ar"):
            raise ValueError("Desteklenen diller: 'tr', 'en', 'ar'")
        self.lang = lang
        self.data_path = Path(data_dir) if data_dir else Path(__file__).parent / "data"
        self._catalog = self._load_json("catalog.json")
        self._works = self._load_json("works.json")
        self._evidence = self._load_json("evidence.json")
        self._scholars = self._load_json("scholars.json")
        self._usul = self._load_json("usul.json")
        self._fatwas = None  # ilk kullanımda okunur

    def _load_json(self, rel_path: str) -> Any:
        target = self.data_path / rel_path
        if not target.exists():
            return {}
        with open(target, "r", encoding="utf-8") as f:
            return json.load(f)

    def _t(self, obj: Any) -> Any:
        if isinstance(obj, dict):
            return obj.get(self.lang) or obj.get("en") or next(iter(obj.values()), "")
        return obj

    def get_schools(self) -> List[Dict[str, Any]]:
        """Dört mezhebin temel bilgilerini, kurucularını ve yayıldığı bölgeleri döndürür."""
        return [
            {
                "id": s.get("id"),
                "name": self._t(s.get("name")),
                "founder": self._t(s.get("founder")),
                "eponym": self._t(s.get("eponym")),
                "born_hijri": s.get("born"),
                "died_hijri": s.get("died"),
                "city": self._t(s.get("city")),
                "students": self._t(s.get("students")),
                "regions": self._t(s.get("regions")),
            }
            for s in self._catalog.get("schools", [])
        ]

    def list_topics(self) -> List[Dict[str, Any]]:
        """Sistemdeki tüm fıkıh konu başlıklarını listeler."""
        topics = []
        for rel_file in self._catalog.get("topics", []):
            raw = self._load_json(rel_file)
            if not raw:
                continue
            section = rel_file.split("/")[1] if "/" in rel_file else "general"
            topics.append({
                "id": raw.get("id"),
                "section": section,
                "title": self._t(raw.get("title")),
                "path": self._t(raw.get("path")),
                "file": rel_file,
                "question_count": len(raw.get("questions", [])),
            })
        return topics

    def _source(self, raw: Dict[str, Any]) -> Dict[str, Any]:
        """Bir görüşün kaynağı: eser, müellif, baskı, cilt, sayfa ve Arapça alıntı."""
        work = next((w for w in self._works if w.get("id") == raw.get("work")), {})
        suffix = "_ar" if self.lang == "ar" else ""
        author = work.get("author" + suffix)
        title = work.get("title" + suffix) or raw.get("work")
        vol, page = raw.get("vol"), raw.get("page")
        place = "/".join(str(x) for x in (vol, page) if x)
        return {
            "work": raw.get("work"),
            "author": author,
            "title": title,
            "edition": work.get("edition"),
            "vol": vol,
            "page": page,
            "quote": raw.get("quote"),
            "citation": ", ".join(x for x in (author, title, place) if x),
        }

    def get_topic(self, topic_id: str) -> Dict[str, Any]:
        """Belirli bir konudaki tüm soruları ve dört mezhebin hükümlerini getirir."""
        target_raw = None
        for rel_file in self._catalog.get("topics", []):
            raw = self._load_json(rel_file)
            if raw.get("id") == topic_id:
                target_raw = raw
                break

        if not target_raw:
            raise KeyError(f"Konu bulunamadı: {topic_id}")

        questions = []
        for q in target_raw.get("questions", []):
            answer_labels = {
                a["id"]: self._t(a.get("label"))
                for a in q.get("answers", [])
            }
            positions = {}
            for school_id, pos in q.get("positions", {}).items():
                ans_id = pos.get("answer")
                sources = [self._source(s) for s in pos.get("sources", [])]
                positions[school_id] = {
                    "answer_id": ans_id,
                    "answer": answer_labels.get(ans_id, ans_id),
                    "term": pos.get("term"),
                    "basis": pos.get("basis"),
                    "note": self._t(pos.get("note")),
                    "source": "; ".join(s["citation"] for s in sources) or None,
                    "quote": "\n".join(s["quote"] for s in sources if s["quote"]) or None,
                    "sources": sources,
                }
            questions.append({
                "id": q.get("id"),
                "question": self._t(q.get("text")),
                "positions": positions,
                "evidence": q.get("evidence", []),
            })

        return {
            "id": target_raw.get("id"),
            "title": self._t(target_raw.get("title")),
            "lead": self._t(target_raw.get("lead")),
            "questions": questions,
        }

    def compare(self, topic_id: str, question_id: str, schools: Optional[List[str]] = None) -> Dict[str, Any]:
        """Tek bir fıkhi meselede mezhepleri yan yana kıyaslar."""
        topic = self.get_topic(topic_id)
        question = next((q for q in topic["questions"] if q["id"] == question_id), None)
        if not question:
            raise KeyError(f"Soru bulunamadı: {question_id}")

        target_schools = schools or ["hanafi", "maliki", "shafii", "hanbali"]
        filtered_positions = {
            s: question["positions"][s]
            for s in target_schools
            if s in question["positions"]
        }

        answers = {p["answer_id"] for p in filtered_positions.values()}
        return {
            "topic": topic["title"],
            "question": question["question"],
            "consensus": len(answers) == 1,
            "positions": filtered_positions,
            "evidence": [self.get_evidence(ev_id) for ev_id in question.get("evidence", [])],
        }

    def get_evidence(self, evidence_id: str) -> Dict[str, Any]:
        """Ayet, hadis veya fıkhi kaide delilini Arapça metni ve tercümesiyle döndürür."""
        if isinstance(self._evidence, list):
            ev = next((item for item in self._evidence if item.get("id") == evidence_id), None)
        else:
            ev = next((i for i in self._evidence if i.get("id") == evidence_id), None) if isinstance(self._evidence, list) else self._evidence.get(evidence_id)
        if not ev:
            return {"id": evidence_id, "found": False}
        return {
            "id": evidence_id,
            "type": ev.get("kind"),
            "ref": self._t(ev.get("ref")),
            "arabic": ev.get("ar"),
            "translation": self._t(ev.get("text")),
        }

    def get_term(self, term_key: str, school: str = "general") -> Dict[str, Any]:
        """Bir fıkıh teriminin genel veya belirli bir mezhepteki özel tanımını getirir."""
        if school not in ("general", "hanafi", "maliki", "shafii", "hanbali"):
            raise ValueError("Desteklenen sözlükler: general, hanafi, maliki, shafii, hanbali")
        general = {t["id"]: t for t in self._load_json("terms/general.json") or []}
        if school == "general":
            term = general.get(term_key)
        else:
            raw = self._load_json(f"terms/{school}.json")
            term = next((t for t in raw.get("terms", []) if t["id"] == term_key), None)
        if not term:
            return {"term": term_key, "school": school, "found": False}
        return {
            "term": term_key,
            "school": school,
            "arabic": general.get(term_key, {}).get("ar"),
            "transliteration": general.get(term_key, {}).get("latin"),
            "definition": self._t(term.get("def")),
        }

    def _fatwa_list(self) -> List[Dict[str, Any]]:
        if self._fatwas is None:
            raw = self._load_json("fatwas/diyanet.json")
            self._fatwas = [{**f, "source": raw.get("source")} for f in raw.get("fatwas", [])]
        return self._fatwas

    def list_fatwa_categories(self) -> List[Dict[str, Any]]:
        """Fetva konularını, alt konuları ve fetva sayılarıyla döndürür."""
        categories: Dict[str, Dict[str, int]] = {}
        for f in self._fatwa_list():
            subs = categories.setdefault(f["category"], {})
            subs[f["subcategory"]] = subs.get(f["subcategory"], 0) + 1
        return [{"category": name, "count": sum(subs.values()), "subcategories": subs}
                for name, subs in categories.items()]

    def get_fatwa(self, fatwa_id: str) -> Dict[str, Any]:
        """Bir fetvayı tam metni, kaynağı ve bağlantısıyla getirir. Metinler yalnızca Türkçedir."""
        for f in self._fatwa_list():
            if f["id"] == fatwa_id:
                return dict(f)
        raise KeyError(f"Fetva bulunamadı: {fatwa_id}")

    def search_fatwas(self, query: str, category: Optional[str] = None) -> List[Dict[str, Any]]:
        """Bütün kelimeleri içeren fetvaları getirir; kelimeleri sorusunda geçenler önce gelir."""
        words = normalize(query).split()
        in_question, in_answer = [], []
        for f in self._fatwa_list():
            if category is not None and f["category"] != category:
                continue
            question = normalize(f["question"])
            if all(w in question for w in words):
                in_question.append(dict(f))
                continue
            text = f"{question} {normalize(f['short_answer'] or '')} {normalize(f['answer'])}"
            if all(w in text for w in words):
                in_answer.append(dict(f))
        return in_question + in_answer

    def search(self, query: str) -> List[Dict[str, Any]]:
        """Tüm fıkıh soruları içinde arar; büyük/küçük harf, şapka ve hareke farkı gözetmez."""
        needle = normalize(query).strip()
        hits = []
        for rel_file in self._catalog.get("topics", []):
            raw = self._load_json(rel_file)
            if not raw:
                continue
            topic_id = raw.get("id")
            topic_title = self._t(raw.get("title"))
            for q in raw.get("questions", []):
                q_text = self._t(q.get("text"))
                if not needle or needle in normalize(str(q_text)):
                    hits.append({
                        "topic_id": topic_id,
                        "topic_title": topic_title,
                        "question_id": q.get("id"),
                        "question": q_text,
                    })
        return hits
