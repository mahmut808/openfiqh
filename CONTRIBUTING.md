# Contributing to openfiqh

Thank you for helping. Accuracy matters more than size: one checked question is worth more than a hundred unchecked ones.

## Ways to help
- Check a quotation against a printed edition and report typos.
- Review a topic if you have studied fiqh.
- Add a question, a test or an example.

## Rules for data
1. Every position names the book, volume, page and the Arabic passage, copied exactly from a named edition.
2. No Arabic text written from memory or by an AI. No text from modern works under copyright.
3. Say which school's relied-upon view it is. Do not choose between the schools.
4. New positions are marked `"status": "draft"`. Only a reviewer marks them `"reviewed"`, after reading the passage.
5. If you used an AI tool, say so in the pull request.

## Where the data is
- Questions: `src/openfiqh/data/topics/<section>/<topic>.json`
- Books: `src/openfiqh/data/works.json`
- Verses and hadith: `src/openfiqh/data/evidence.json`

Copy the shape of an existing question. When the number of questions changes, update the counts table in `README.md`.

## Run the checks
    pip install -e . pytest
    pytest

Small pull requests are easier to review. A pull request is merged after the checks pass and a maintainer has read the sources.
