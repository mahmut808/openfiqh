# openfiqh

Open-source Python SDK for comparative Islamic jurisprudence and Islamic finance.

## Install

    pip install openfiqh

## Quick Start

    from openfiqh import OpenFiqh, ZakatCalculator, IslamicFinance

    sdk = OpenFiqh(lang="en")
    print(sdk.compare("wudu.obligatory", "niyya"))
    print(ZakatCalculator("hanafi").calculate(cash=10000))
    print(IslamicFinance().murabaha_plan(50000, 12, 12))

## Disclaimer

For educational and software development purposes only; not a binding fatwa.
