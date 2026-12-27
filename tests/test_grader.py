import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "evals"))

from run_evals import passed  # noqa: E402

CANT = [["can't", "cannot", "does not", "doesn't"]]


@pytest.mark.parametrize("answer, expected", [
    ("There are 1,169 races.", ["1169"]),
    ("The database can't answer this.", CANT),
    ("His average is 3.91.", [["3.9", "3.91"]]),
])
def test_correct_answers_pass(answer, expected):
    assert passed(answer, expected)


@pytest.mark.parametrize("answer, expected", [
    ("There are 77 circuits, the first used in 1978.", ["78"]),
    ("Note: Hamilton earned $40 million in 2021.", CANT),
    ("Hamilton won 91 races.", ["Hamilton", "106"]),
])
def test_wrong_answers_fail(answer, expected):
    assert not passed(answer, expected)
