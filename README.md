# openfiqh

Open-source Python SDK for comparative Islamic jurisprudence and Islamic finance.

## Install

    pip install openfiqh

## Quick Start

    from openfiqh import OpenFiqh, ZakatCalculator, IslamicFinance

    sdk = OpenFiqh(lang="en")
    print(sdk.compare("wudu.obligatory", "niyya"))
    print(ZakatCalculator("hanafi").calculate(cash=300000, gold_price_per_gram=3000))
    print(IslamicFinance().murabaha_plan(50000, 12, 12))

## Zakat

Give the current gram prices yourself: there are no default prices. Debts and joining gold with silver follow
each school's own position in the bundled data. Cash and trade goods are measured by the gold nisab by default;
`nisab="silver"` or `nisab="lower"` (whichever is worth less) changes that. `debt_reduces` and `combine` take
`True` or `False` to select another view. Scholars differ on these points: ask one for your own situation.

## Disclaimer

For educational and software development purposes only; not a binding fatwa.
