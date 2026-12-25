# openfiqh

**openfiqh**, gelistiricilerin Islam hukuku (mukayeseli fikih) ve Islami finans alaninda uygulamalar, yapay zeka asistanlari (RAG) ve analiz araclari gelistirebilmesi icin hazirlanmis acik kaynakli Python SDK kutuphanesidir.

## Kurulum

    pip install openfiqh

## Hizli Baslangic

    from openfiqh import OpenFiqh, ZakatCalculator, IslamicFinance

    client = OpenFiqh(lang="tr")
    res = client.compare("wudu.obligatory", "niyya")
    print(res["question"])
    print("Hanefi:", res["positions"]["hanafi"]["answer"])

    zakat = ZakatCalculator(school="hanafi")
    print(zakat.calculate(cash=350000, gold_grams=20))

    fin = IslamicFinance()
    print(fin.murabaha_plan(cost=100000, profit_rate=18, months=12))

## Veri ve Modul Kapsami

- **Mezhepler:** 4 Sunnî mezhep (Hanefî, Mâlikî, Şâfiî, Hanbelî)
- **Mukayeseli Fikih:** 17 kategori, 91 konu dosyasi, 296 karsilastirmali fikih kaydi
- **Islami Finans:** Zekat nisabi hesaplayici, Murabaha/Mudarebe motoru ve AAOIFI sozlesme standartlari

## Not

Paket, mukayeseli referans ve yazilim gelistirme amacli yapilandirilmis veri sunar; baglayici fetva yerine gecmez.