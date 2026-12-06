"""Review of Draft 4b, F02: every row of the established-session regression matrix (pipeline/e_matrix.py)."""
import pytest
from pipeline import e_matrix


@pytest.mark.parametrize("case", e_matrix.CASES, ids=[c[0] for c in e_matrix.CASES])
def test_e_matrix(case):
    name, ses, rf, cut, exp, note = case
    assert e_matrix.run(ses, rf, cut) == exp, name
