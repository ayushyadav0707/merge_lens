from toy_math import add_tax, double


def test_add_tax():
    assert add_tax(10) == 12


def test_double():
    assert double(6) == 12
