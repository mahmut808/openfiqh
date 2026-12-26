from openfiqh.core.data import DATA_DIR
from openfiqh.core.validate import validate


def test_bundled_data_passes_the_validator():
    report = validate(DATA_DIR)
    assert report.ok and not report.warnings, [str(i) for i in report.issues]
