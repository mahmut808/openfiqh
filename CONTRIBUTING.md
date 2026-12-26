# Contributing to openfiqh

Thank you for helping. **Accuracy matters more than size:** one checked question is worth more than a hundred unchecked ones.

openfiqh is for learning and software development. It does not give fatwas.

## Who can help

| If you | You can |
|---|---|
| read Arabic | compare quotations with printed editions |
| have studied fiqh | review a topic: does each short answer follow from its passage? |
| write code | add tests, examples or features |
| are anyone at all | report a mistake |

## Report a mistake (no coding needed)

Open an [issue](https://github.com/mahmut808/openfiqh/issues) and give:

- the topic and question (for example `wudu.obligatory`, `face`)
- what is wrong, and what you think is right
- your source: book, edition, volume and page

## Send a change

1. Fork the repository on GitHub and clone your fork.
2. Set up and run the tests:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e . pytest
pytest
```

3. Make one small change on a new branch.
4. Run `pytest` again.
5. Open a pull request and fill in the form.

## Where things are

| Path | Contents |
|---|---|
| `src/openfiqh/data/catalog.json` | schools, bases and the list of topic files |
| `src/openfiqh/data/topics/<section>/<topic>.json` | questions and positions |
| `src/openfiqh/data/works.json` | the books that are cited |
| `src/openfiqh/data/evidence.json` | Qur'an verses and hadith |
| `src/openfiqh/data/terms/` | terms, general and per school |
| `src/openfiqh/finance.py` | zakat and Islamic finance calculators |

## The shape of a question

```json
{
  "id": "face",
  "text": {"en": "...", "tr": "...", "ar": "..."},
  "answers": [
    {"id": "valid", "label": {"en": "valid", "tr": "...", "ar": "..."}},
    {"id": "invalid", "label": {"en": "invalid", "tr": "...", "ar": "..."}}
  ],
  "terms": ["fard"],
  "evidence": ["quran:5:6"],
  "positions": {
    "hanafi": {
      "answer": "invalid",
      "term": "fard",
      "basis": "mufta_bihi",
      "status": "draft",
      "sources": [{"work": "quduri", "page": 11, "quote": "..."}]
    }
  }
}
```

- All four schools need a position: `hanafi`, `maliki`, `shafii`, `hanbali`. The example shows one.
- `answer` is one of the `answers` ids of the same question.
- `basis` names the relied-upon view as the school names it: `mufta_bihi` (Hanafi), `mashhur` (Maliki), `asahh` (Shafi'i), `madhhab` (Hanbali).
- `work` is an id from `works.json`. Add `vol` when the book has volumes.
- `term`, `terms` and `evidence` are optional. A term must exist in that school's dictionary.
- Do not rename an existing `id`: other code and data refer to it.

## Rules for data

1. Every position names the book, volume, page and Arabic passage.
2. Copy the passage exactly from a named edition. Do not silently correct it: report the suspected typo.
3. No Arabic text written from memory or produced by an AI.
4. No text from modern works under copyright.
5. Give each school's relied-upon view. Do not choose between the schools.
6. New positions are `"status": "draft"`. Only a reviewer who has read the passage marks them `"reviewed"`.
7. Agreement of the four schools is not *ijmāʿ*. Do not claim it unless a source does.
8. AI tools are welcome, on one condition: **a person checks the result.** See below.

## Using AI tools

You may use AI tools for code, tests, translations and research, **provided that a person verifies everything before sending it.**

- Read every line of what the tool produced. You are responsible for it, not the tool.
- Check each reference in the source itself: the book, the page and the wording.
- Arabic source text must still be copied from the edition, never taken from the tool's output.
- Say in the pull request which tool you used and what you checked.

## Rules for code

- Python 3.10 or newer, no new dependencies without discussion.
- Add a test for every change in behaviour.
- A calculator must refuse bad input rather than return a wrong number.
- Where schools differ, follow each school and name the source in the docstring.

## Numbers in the README

`tests/test_readme.py` checks the counts and the examples in `README.md`. If you add questions, update the counts table.

## Where help is wanted

- Typos in quotations that came from digital copies
- Verse and hadith references (for example `quran:71:10` also contains verse 11)
- A review of the zakat rules by someone who has studied fiqh
- A command-line interface

## Review

A pull request is merged when the checks pass and a maintainer has read the sources. Small changes are reviewed faster. Please be respectful: differences between the schools are to be presented, not argued.

By contributing you agree that your work is released under the [MIT License](LICENSE).
