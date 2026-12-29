<h1 align="center">openfiqh</h1>

<p align="center">
  <strong>Comparative Islamic jurisprudence for Python</strong><br>
  The Hanafi, Maliki, Shafi'i and Hanbali schools side by side, with the book, page and Arabic passage behind every position.
</p>

<p align="center">
  <a href="https://pypi.org/project/openfiqh/"><img src="https://img.shields.io/pypi/v/openfiqh" alt="PyPI version"></a>
  <a href="https://pypi.org/project/openfiqh/"><img src="https://img.shields.io/pypi/pyversions/openfiqh" alt="Python versions"></a>
  <a href="https://github.com/mahmut808/openfiqh/blob/main/LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue" alt="MIT License"></a>
</p>

---

## Features

- **Four schools, one question.** Every question has an answer from each of the four schools, so they can be compared directly.
- **Sourced.** Every position gives its book, page and the Arabic passage it rests on.
- **Evidence.** Qur'an verses and hadith, where a question has them, in Arabic and in translation.
- **Three languages.** Content in English, Turkish and Arabic.
- **Diyanet fatwas.** 985 fatwas of the Turkish High Board of Religious Affairs, in Turkish, each with its link.
- **Zakat and Islamic finance.** Zakat by the rules of each school, murabaha plans and mudarabah profit sharing.
- **Light.** Pure Python, no dependencies, works offline.

| Topics | Questions | Positions | Verses and hadith |
|:---:|:---:|:---:|:---:|
| 92 | 313 | 1,252 | 126 |

## Installation

~~~bash
pip install openfiqh
~~~

Requires Python 3.10 or newer.

## Quick start

~~~python
from openfiqh import OpenFiqh

fiqh = OpenFiqh(lang="en")          # "en", "tr" or "ar"
result = fiqh.compare("wudu.obligatory", "niyya")

print(result["question"])
for school, position in result["positions"].items():
    print(f"{school:8} {position['answer']:8} {position['source']}")
~~~

~~~text
Is wudu valid without an intention?
hanafi   valid    al-Marghīnānī, al-Hidāya, 1/16
maliki   invalid  Khalīl ibn Isḥāq, al-Mukhtaṣar, 19
shafii   invalid  al-Nawawī, Minhāj al-Ṭālibīn, 12
hanbali  invalid  al-Buhūtī, Kashshāf al-Qināʿ, 1/85
~~~

## Usage

### Topics and search

~~~python
from openfiqh import OpenFiqh

fiqh = OpenFiqh(lang="en")

topics = fiqh.list_topics()                     # id, title, section, path, question_count
topic = fiqh.get_topic("wudu.obligatory")       # every question of a topic
hits = fiqh.search("intention")                 # ignores case, accents and Arabic vowel marks
two = fiqh.compare("wudu.obligatory", "niyya", schools=["hanafi", "shafii"])
~~~

### Sources of a position

~~~python
from openfiqh import OpenFiqh

fiqh = OpenFiqh(lang="en")
position = fiqh.compare("wudu.obligatory", "niyya")["positions"]["hanafi"]

position["source"]      # "al-Marghīnānī, al-Hidāya, 1/16"
position["quote"]       # the Arabic passage
position["term"]        # the id of the school's own term, or None (most positions have none)
position["note"]        # a short explanation, or None
position["sources"]     # list: author, title, edition, vol, page, quote, citation
~~~

`consensus` in a comparison means only that the schools compared give the same answer. It is not a claim of *ijmāʿ*.

### Terms and evidence

~~~python
from openfiqh import OpenFiqh

fiqh = OpenFiqh(lang="en")

fiqh.get_term("fard", school="hanafi")          # a school's own definition
fiqh.get_term("fard")                           # the general definition
fiqh.get_evidence("quran:5:6")                  # reference, Arabic text, translation
~~~

### Diyanet fatwas

985 fatwas of Türkiye's High Board of Religious Affairs (*Din İşleri Yüksek Kurulu*), in Turkish only.

~~~python
from openfiqh import OpenFiqh

fiqh = OpenFiqh(lang="tr")

fiqh.list_fatwa_categories()                    # category, count, subcategories
hits = fiqh.search_fatwas("kıdem tazminatı")    # every word must occur; matches in the question come first
fatwa = fiqh.get_fatwa(hits[0]["id"])

fatwa["question"], fatwa["answer"]              # the Board's text
fatwa["short_answer"]                           # a summary, or None
fatwa["source"], fatwa["url"], fatwa["date"]    # where it comes from
~~~

### Ask from the terminal

~~~bash
openfiqh "iğne orucu bozar mı"    # one question
openfiqh                          # ask one after another
~~~

It looks for the closest of the Diyanet questions by their words and says so when none is close. Read the question it found: it may not be the one you meant.

### Zakat

~~~python
from openfiqh import ZakatCalculator

result = ZakatCalculator("hanafi").calculate(
    cash=300_000,
    gold_grams=20,
    debts=50_000,
    gold_price_per_gram=3_000,      # always give the current price
)
print(result["eligible"], result["zakat_due"])      # True 7750.0
~~~

| Argument | Meaning |
|---|---|
| `cash`, `trade_goods`, `debts` | Amounts in your currency |
| `gold_grams`, `silver_grams` | Weight in grams |
| `gold_price_per_gram`, `silver_price_per_gram` | Current prices. There are no defaults: a missing price that is needed raises `ValueError` |
| `nisab` | Measure for cash and trade goods: `"gold"` (default), `"silver"`, or `"lower"`, whichever is worth less |
| `debt_reduces` | Whether debts are deducted. By default the school's own position |
| `combine` | Whether gold, silver and cash are added together. By default the school's own position |

| Default rule | Hanafi | Maliki | Shafi'i | Hanbali |
|---|---|---|---|---|
| Debts are deducted | yes | yes | no | yes |
| Gold and silver are joined | by value | by proportion | no | by proportion |
| Gold nisab | 80.18 g | 85 g | 85 g | 85 g |
| Silver nisab | 561.2 g | 595 g | 595 g | 595 g |

The calculator assumes that a full lunar year has passed over the wealth.

### Crop zakat

~~~python
from openfiqh import CropZakat

result = CropZakat("shafii").calculate(harvest_kg=1_000, irrigated_share=0.5)
print(result["eligible"], result["zakat_kg"])      # True 75.0
~~~

`irrigated_share` is the part of the watering that cost money, from 0 to 1. The nisab (five wasq, taken as 653 kg,
an approximation) does not apply in the Hanafi school. Check for yourself which crops your school counts.

### Islamic finance

~~~python
from openfiqh import IslamicFinance

finance = IslamicFinance()

plan = finance.murabaha_plan(cost=50_000, profit_rate=12, months=12)
print(plan["total_price"], plan["monthly_installment"], plan["last_installment"])      # 56000.0 4666.67 4666.63

print(finance.mudarabah_split(net_profit=1_000, rab_al_mal_ratio=60))      # 600 to the investor, 400 to the manager
print(finance.mudarabah_split(net_profit=-1_000, rab_al_mal_ratio=60))     # a loss falls on the investor

contracts = finance.list_contracts()        # contract types with their AAOIFI standard numbers
~~~

`profit_rate` is the total mark-up on the cost, not a yearly rate.

## API

| Call | Returns |
|---|---|
| `OpenFiqh(lang="tr", data_dir=None)` | The client. `data_dir` reads another data folder of the same format |
| `.get_schools()` | The four schools: founder, dates, city, regions |
| `.list_topics()` | All topics |
| `.get_topic(topic_id)` | One topic with its questions and positions |
| `.compare(topic_id, question_id, schools=None)` | One question across the schools, with evidence |
| `.search(query)` | Questions that contain the text |
| `.list_fatwa_categories()` | Subjects of the Diyanet fatwas, with counts |
| `.search_fatwas(query, category=None)` | Diyanet fatwas that contain every word |
| `.get_fatwa(fatwa_id)` | One Diyanet fatwa in full |
| `.get_term(term_key, school="general")` | A term's definition |
| `.get_evidence(evidence_id)` | A verse or hadith |
| `ZakatCalculator(school).calculate(...)` | Zakat due and how it was reached |
| `IslamicFinance()` | `murabaha_plan`, `mudarabah_split`, `list_contracts` |

An unknown topic, question or fatwa raises `KeyError`, an unknown language or school name raises `ValueError`, and an unknown term or evidence id returns `"found": False`.

## Sources

| School | Works cited for the positions |
|---|---|
| Hanafi | al-Qudūrī, *al-Mukhtaṣar* · al-Marghīnānī, *al-Hidāya* · Ibn ʿĀbidīn, *Radd al-Muḥtār* |
| Maliki | Khalīl, *al-Mukhtaṣar* · al-Dardīr, *al-Sharḥ al-Kabīr* |
| Shafi'i | al-Nawawī, *Minhāj al-Ṭālibīn* · Ibn Ḥajar al-Haytamī, *Tuḥfat al-Muḥtāj* |
| Hanbali | Ibn Qudāma, *ʿUmdat al-Fiqh* · al-Buhūtī, *Kashshāf al-Qināʿ* |

The passages are quoted from the books. The questions, short answers, notes and translations are editorial summaries, not the words of the books.

## Upgrading

- **0.4.0:** the `openfiqh` command: ask a question from the terminal.
- **0.3.0:** 985 Diyanet fatwas: `list_fatwa_categories()`, `search_fatwas()`, `get_fatwa()`.
- **0.2.10:** `list_topics()` returns the real topic path.
- **0.2.9:** a mudarabah loss falls on the investor; `murabaha_plan` adds `last_installment`; invalid amounts raise `ValueError`.
- **0.2.8:** zakat follows each school's own rules, and **gram prices are required**. Results of earlier versions can be wrong for silver, and for debts in the Shafi'i school.
- **0.2.7:** every position returns its book, page and passage.

## Development

~~~bash
git clone https://github.com/mahmut808/openfiqh
cd openfiqh
python -m venv .venv && source .venv/bin/activate
pip install -e . pytest
pytest
~~~

Corrections are welcome. For a position, please give the book, edition, volume and page: [open an issue](https://github.com/mahmut808/openfiqh/issues).

## Türkçe

openfiqh, dört Sünni mezhebin görüşlerini aynı soruda yan yana getiren bir Python kütüphanesidir. Her görüş kitabı, sayfası ve Arapça metniyle gelir. Zekât, murabaha ve mudârebe hesapları da vardır.

~~~python
from openfiqh import OpenFiqh

fikih = OpenFiqh(lang="tr")
for sonuc in fikih.search("zekat"):
    print(sonuc["topic_title"], "-", sonuc["question"])
~~~

Öğrenme ve yazılım geliştirme içindir, fetva değildir.

## Disclaimer

For education and software development. This is not a fatwa. The schools hold more views than the ones shown here, and scholars differ on modern questions such as the nisab for paper money. Ask a qualified scholar about your own situation.

## License and credits

[MIT License](https://github.com/mahmut808/openfiqh/blob/main/LICENSE). The comparison data and the core modules come from [fiqhboard](https://github.com/bayramkotan/fiqhboard) by Kotan Tech, also under the MIT License. Quoted works keep their own terms.

The fatwas in `data/fatwas/diyanet.json` belong to T.C. Diyanet İşleri Başkanlığı, Din İşleri Yüksek Kurulu ([kurul.diyanet.gov.tr](https://kurul.diyanet.gov.tr)). **They are not covered by the MIT License.** openfiqh is not affiliated with Diyanet.
