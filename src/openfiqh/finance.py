from typing import Dict, Any, List

class ZakatCalculator:
    """Hanefi ve Cumhur mezheplerine gore zekat nisabi ve tutar hesaplayici."""
    NISAB_GOLD = {"hanafi": 80.18, "maliki": 85.0, "shafii": 85.0, "hanbali": 85.0}
    NISAB_SILVER = {"hanafi": 561.2, "maliki": 595.0, "shafii": 595.0, "hanbali": 595.0}

    def __init__(self, school: str = "hanafi"):
        if school not in self.NISAB_GOLD:
            raise ValueError("Desteklenen mezhepler: hanafi, maliki, shafii, hanbali")
        self.school = school

    def calculate(self, cash: float = 0.0, gold_grams: float = 0.0,
                  silver_grams: float = 0.0, trade_goods: float = 0.0,
                  debts: float = 0.0, gold_price_per_gram: float = 3000.0,
                  silver_price_per_gram: float = 35.0) -> Dict[str, Any]:
        total_assets = cash + trade_goods + (gold_grams * gold_price_per_gram) + (silver_grams * silver_price_per_gram)
        net_wealth = max(0.0, total_assets - debts)
        nisab_threshold = self.NISAB_GOLD[self.school] * gold_price_per_gram
        is_eligible = net_wealth >= nisab_threshold
        zakat_due = round(net_wealth * 0.025, 2) if is_eligible else 0.0
        return {
            "school": self.school,
            "net_wealth": round(net_wealth, 2),
            "nisab_threshold": round(nisab_threshold, 2),
            "eligible": is_eligible,
            "zakat_due": zakat_due,
        }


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
        total_profit = round(cost * (profit_rate / 100.0), 2)
        total_price = round(cost + total_profit, 2)
        monthly_installment = round(total_price / months, 2)
        return {
            "cost": cost,
            "total_profit": total_profit,
            "total_price": total_price,
            "months": months,
            "monthly_installment": monthly_installment,
        }

    def mudarabah_split(self, net_profit: float, rab_al_mal_ratio: float) -> Dict[str, float]:
        mudarib_ratio = 100.0 - rab_al_mal_ratio
        return {
            "investor_share": round(net_profit * (rab_al_mal_ratio / 100.0), 2),
            "entrepreneur_share": round(net_profit * (mudarib_ratio / 100.0), 2),
        }

    def list_contracts(self) -> List[Dict[str, Any]]:
        return [{"id": k, **v} for k, v in self.CONTRACTS.items()]
