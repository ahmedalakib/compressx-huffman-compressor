import pytest

from huffman.analyzer import analyze_text
from huffman.codes import generate_codes
from huffman.decoder import decode_bits
from huffman.frequency import calculate_frequency
from huffman.tree import build_huffman_tree
from huffman.encoder import encode_text


@pytest.mark.parametrize(
    "text",
    [
        "",
        "AAAAA",
        "BANANA",
        " \n\t ",
        "বাংলা ভাষা",
        "Hello 😀 family",
    ],
)
def test_round_trip(text):
    result = analyze_text(text)
    assert result["round_trip_valid"]
    assert result["decoded_text"] == text


def test_single_symbol_code_is_zero():
    root, _ = build_huffman_tree({"A": 5})
    codes = generate_codes(root)
    assert codes == {"A": "0"}
    assert encode_text("AAAAA", codes, root) == "00000"
    assert decode_bits("00000", root) == "AAAAA"


def test_invalid_bits_are_rejected():
    root, _ = build_huffman_tree(calculate_frequency("BANANA"))
    with pytest.raises(ValueError, match="only 0 and 1"):
        decode_bits("01201", root)


def test_truncated_bitstream_is_rejected():
    root, _ = build_huffman_tree(calculate_frequency("ABC"))
    with pytest.raises(ValueError, match="middle"):
        decode_bits("1", root)


def test_empty_payload_metrics():
    result = analyze_text("")
    assert result["payload_bits"] == 0
    assert result["payload_ratio_percent"] is None
    assert result["space_saved_payload_percent"] is None

