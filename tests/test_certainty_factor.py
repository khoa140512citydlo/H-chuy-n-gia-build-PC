from core.certainty_factor import calculate_rule_cf, combine_cf, premise_and_cf, premise_or_cf


def test_combine_positive_cf():
    assert round(combine_cf(0.6, 0.5), 2) == 0.8


def test_calculate_rule_cf():
    assert calculate_rule_cf(0.9, 0.8) == 0.7200000000000001


def test_premise_and_or_cf():
    values = [0.8, 0.6, 0.9]
    assert premise_and_cf(values) == 0.6
    assert premise_or_cf(values) == 0.9
