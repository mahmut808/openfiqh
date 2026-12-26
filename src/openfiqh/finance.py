import math
from typing import Dict, Any, List, Optional


class ZakatCalculator:
    """Nakit, altın, gümüş ve ticaret malı için zekât hesabı (kırkta bir).

    Mezhep farkları paketin kendi verisinden gelir (topics/zakat/zakat.wealth.json):
    - gold_silver: Şâfiî'de altın ile gümüş nisap için birleştirilmez; Hanefî'de değerle,
      Mâlikî ve Hanbelî'de oranla birleştirilir.
    - debt: Şâfiî'nin en kuvvetli görüşünde borç zekâtı düşürmez; diğer üçünde düşürür.
    Varsayımlar: malların üzerinden bir yıl geçmiştir; Şâfiî'de nakit ve ticaret malı,
    altın ve gümüşten ayrı bir grup sayılır (combine=True ile birleştirilir). Fetva değildir.
    """
    NISAB_GOLD = {"hanafi": 80.18, "maliki": 85.0, "shafii": 85.0, "hanbali": 85.0}
    NISAB_SILVER = {"hanafi": 561.2, "maliki": 595.0, "shafii": 595.0, "hanbali": 595.0}
    DEBT_REDUCES = {"hanafi": True, "maliki": True, "shafii": False, "hanbali": True}
    COMBINES = {"hanafi": "value", "maliki": "parts", "shafii": None, "hanbali": "parts"}
    RATE = 0.025

    def __init__(self, school: str = "hanafi"):
        if school not in self.NISAB_GOLD:
            raise ValueError("Desteklenen mezhepler: hanafi, maliki, shafii, hanbali")
        self.school = school

    def calculate(self, cash: float = 0.0, gold_grams: float = 0.0,
                  silver_grams: float = 0.0, trade_goods: float = 0.0,
                  debts: float = 0.0, gold_price_per_gram: Optional[float] = None,
                  silver_price_per_gram: Optional[float] = None,
                  nisab: str = "gold", debt_reduces: Optional[bool] = None,
                  combine: Optional[bool] = None) -> Dict[str, Any]:
        """nisab: nakit ve ticaret malının ölçüsü: "gold", "silver" veya "lower" (değeri küçük olan).
        Kudûrî (s. 57) ve Umdetü'l-Fıkh (s. 38) ticaret malında fakire yararlı, küçük nisabı esas alır.
        debt_reduces, combine: None ise mezhebin görüşü; True/False ile değiştirilebilir."""
        if nisab not in ("gold", "silver", "lower"):
            raise ValueError("nisab 'gold', 'silver' veya 'lower' olmalı")
        amounts = {"cash": cash, "gold_grams": gold_grams, "silver_grams": silver_grams,
                   "trade_goods": trade_goods, "debts": debts}
        for name, value in amounts.items():
            if not math.isfinite(value) or value < 0:
                raise ValueError(f"{name} negatif olmayan bir sayı olmalı")
        gold_price = self._price("gold", gold_price_per_gram, gold_grams > 0 or nisab != "silver")
        silver_price = self._price("silver", silver_price_per_gram, silver_grams > 0 or nisab != "gold")

        gold_nisab = self.NISAB_GOLD[self.school]
        silver_nisab = self.NISAB_SILVER[self.school]
        if nisab == "lower":
            nisab = "gold" if gold_nisab * gold_price <= silver_nisab * silver_price else "silver"
        threshold = gold_nisab * gold_price if nisab == "gold" else silver_nisab * silver_price
        money, gold, silver = cash + trade_goods, gold_grams * gold_price, silver_grams * silver_price

        reduces = self.DEBT_REDUCES[self.school] if debt_reduces is None else debt_reduces
        deducted = min(debts, money + gold + silver) if reduces else 0.0
        # Borç önce nakit ve ticaret malından, kalanı altın ile gümüşten değerleri oranında düşülür.
        from_money = min(deducted, money)
        money -= from_money
        metals = gold + silver
        if metals > 0:
            keep = max(0.0, 1 - (deducted - from_money) / metals)
            gold, silver = gold * keep, silver * keep

        shares = {
            "money": money / threshold,
            "gold": gold / (gold_nisab * gold_price) if gold else 0.0,
            "silver": silver / (silver_nisab * silver_price) if silver else 0.0,
        }
        values = {"money": money, "gold": gold, "silver": silver}
        total = money + gold + silver
        combines = self.COMBINES[self.school]
        if combine is not None:
            combines = (combines or "parts") if combine else None
        if combines is None:
            due = [k for k in values if self._reaches(shares[k])]
        else:
            joined = total / threshold if combines == "value" else sum(shares.values())
            eligible = self._reaches(joined) or any(self._reaches(x) for x in shares.values())
            due = [k for k in values if values[k] > 0] if eligible else []
        zakatable = sum(values[k] for k in due)
        return {
            "school": self.school,
            "net_wealth": round(total, 2),
            "nisab_threshold": round(threshold, 2),
            "eligible": bool(due),
            "zakat_due": round(zakatable * self.RATE, 2),
            "zakatable_wealth": round(zakatable, 2),
            "debts_deducted": round(deducted, 2),
            "nisab_basis": nisab,
        }

    @staticmethod
    def _reaches(share: float) -> bool:
        return share >= 1 - 1e-9        # 0.3 + 0.7 gibi toplamlarda kayan nokta payı

    @staticmethod
    def _price(metal: str, value: Optional[float], needed: bool) -> float:
        if value is None:
            if needed:
                raise ValueError(f"{metal}_price_per_gram gerekli: güncel gram fiyatını verin")
            return 0.0
        if not math.isfinite(value) or value <= 0:
            raise ValueError(f"{metal}_price_per_gram sıfırdan büyük olmalı")
        return value


class CropZakat:
    """Ekin ve meyve zekâtı (öşür). Miktarlar kilogramdır; fetva değildir.

    Nisap: Mâlikî, Şâfiî ve Hanbelî'de beş vesk; Ebû Hanîfe'ye göre alt sınır yoktur.
    Oran: emeksiz sulanan (yağmur, akarsu) onda bir; masrafla sulanan yirmide bir.
    Karışık sulama:
    - Hanefî: çoğunluk esas; eşitse yirmide bir (dörtte üç öşür diyen de var). ed-Dürrü'l-Muhtâr s. 136
    - Mâlikî: her kısım kendi hükmüyle (çoğunluğa bakılması ihtilaflı). Muhtasar-ı Halîl s. 55
    - Şâfiî: eşitse dörtte üç öşür; değilse en kuvvetli görüşte oranla. Minhâc s. 67
    - Hanbelî: eşitse dörtte üç öşür; değilse faydası çok olan. Zâdü'l-Müstakni' s. 75
    Hangi ürünün zekâta tabi olduğu mezhebe göre değişir; bunu kullanıcı kontrol etmelidir.
    """
    # Beş veskin ağırlığı ürüne ve hesaba göre değişir; 653 kg yaygın bir yaklaşık değerdir.
    NISAB_KG = {"hanafi": 0.0, "maliki": 653.0, "shafii": 653.0, "hanbali": 653.0}

    def __init__(self, school: str = "hanafi"):
        if school not in self.NISAB_KG:
            raise ValueError("Desteklenen mezhepler: hanafi, maliki, shafii, hanbali")
        self.school = school

    def calculate(self, harvest_kg: float, irrigated_share: float = 0.0, vegetable: bool = False) -> dict:
        """irrigated_share: masraflı sulamanın payı, 0 (hepsi yağmur) ile 1 (hepsi masraflı) arası.
        vegetable: sebze gibi dayanmayan ürün; yalnız Hanefî'de zekâta tabidir."""
        if not math.isfinite(harvest_kg) or harvest_kg < 0:
            raise ValueError("harvest_kg negatif olmayan bir sayı olmalı")
        if not 0 <= irrigated_share <= 1:
            raise ValueError("irrigated_share 0 ile 1 arasında olmalı")
        nisab = self.NISAB_KG[self.school]
        exempt = vegetable and self.school != "hanafi"
        eligible = not exempt and harvest_kg > 0 and harvest_kg >= nisab
        rate = self._rate(irrigated_share)
        return {
            "school": self.school,
            "nisab_kg": nisab,
            "eligible": eligible,
            "rate": rate,
            "zakat_kg": round(harvest_kg * rate, 2) if eligible else 0.0,
        }

    def _rate(self, share: float) -> float:
        proportional = round(0.10 - 0.05 * share, 4)
        if self.school in ("maliki", "shafii"):
            return proportional
        if share > 0.5:
            return 0.05
        if share < 0.5:
            return 0.10
        return 0.05 if self.school == "hanafi" else 0.075


class IslamicFinance:
    """Katilim finans sozlesmeleri (Murabaha, Mudarebe, Musareke) ve AAOIFI standartlari."""
    CONTRACTS: Dict[str, Dict[str, Any]] = {
        "murabaha": {"name": "Murabaha", "aaoifi_std": 8, "type": "Maliyet + Kar Marjli Satis"},
        "mudarabah": {"name": "Mudarebe", "aaoifi_std": 13, "type": "Emek-Sermaye Ortakligi"},
        "musharakah": {"name": "Musareke", "aaoifi_std": 12, "type": "Sermaye Ortakligi"},
        "ijarah": {"name": "Icara", "aaoifi_std": 9, "type": "Finansal Kiralama"},
        "sukuk": {"name": "Sukuk", "aaoifi_std": 17, "type": "Varliga Dayali Kira Sertifikasi"},
        "salam": {"name": "Selem", "aaoifi_std": 10, "type": "Pesin Bedelli Vadeli Mal Satisi"},
        "istisna": {"name": "Istisna", "aaoifi_std": 11, "type": "Eser / Imalat Sozlesmesi"},
    }

    def murabaha_plan(self, cost: float, profit_rate: float, months: int) -> Dict[str, Any]:
        """profit_rate: maliyete eklenen toplam kâr yüzdesi (yıllık oran değildir).
        Yuvarlama farkı son taksite yansır; taksitlerin toplamı satış fiyatına eşittir."""
        if not math.isfinite(cost) or cost <= 0:
            raise ValueError("cost sıfırdan büyük olmalı")
        if not math.isfinite(profit_rate) or profit_rate < 0:
            raise ValueError("profit_rate negatif olamaz")
        if not isinstance(months, int) or isinstance(months, bool) or months < 1:
            raise ValueError("months en az 1 olan bir tam sayı olmalı")
        total_profit = round(cost * (profit_rate / 100.0), 2)
        total_price = round(cost + total_profit, 2)
        monthly_installment = round(total_price / months, 2)
        if monthly_installment * (months - 1) > total_price:      # çok küçük tutarda son taksit eksiye düşmesin
            monthly_installment = math.floor(total_price * 100 / months) / 100
        return {
            "cost": cost,
            "total_profit": total_profit,
            "total_price": total_price,
            "months": months,
            "monthly_installment": monthly_installment,
            "last_installment": round(total_price - monthly_installment * (months - 1), 2),
        }

    def mudarabah_split(self, net_profit: float, rab_al_mal_ratio: float) -> Dict[str, float]:
        """Kâr anlaşılan orana göre bölünür. Zarar (negatif net_profit) bütünüyle sermayedarındır;
        emek sahibinin kusuru veya sözleşmeye aykırılığı varsa hüküm değişir, burada hesaplanmaz."""
        if not math.isfinite(net_profit):
            raise ValueError("net_profit bir sayı olmalı")
        if not 0 <= rab_al_mal_ratio <= 100:
            raise ValueError("rab_al_mal_ratio 0 ile 100 arasında olmalı")
        if net_profit < 0:
            return {"investor_share": round(net_profit, 2), "entrepreneur_share": 0.0}
        investor = round(net_profit * (rab_al_mal_ratio / 100.0), 2)
        return {"investor_share": investor, "entrepreneur_share": round(net_profit - investor, 2)}

    def list_contracts(self) -> List[Dict[str, Any]]:
        return [{"id": k, **v} for k, v in self.CONTRACTS.items()]
