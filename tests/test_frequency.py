import pytest

from huffman.frequency import calculate_frequency


def test_empty_frequency():
    assert calculate_frequency("") == {}


def test_unicode_code_point_frequency():
    assert calculate_frequency("Aামা😀😀") == {"A": 1, "া": 2, "ম": 1, "😀": 2}


def test_rejects_non_string():
    with pytest.raises(TypeError, match="text must be a string"):
        calculate_frequency(None)

