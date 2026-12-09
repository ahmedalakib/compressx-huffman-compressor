import pytest

from huffman.container import CXHError, create_cxh, parse_cxh


@pytest.mark.parametrize("text", ["", "AAAAA", "BANANA", "বাংলা", "Hello 😀", " \n\t punctuation!?"])
def test_cxh_round_trip(text):
    container = create_cxh(text)
    parsed = parse_cxh(container)
    assert parsed["text"] == text
    assert parsed["container_bytes"] == len(container)


def test_cxh_header_rejects_corruption():
    container = bytearray(create_cxh("BANANA"))
    container[10] ^= 1
    with pytest.raises(CXHError):
        parse_cxh(bytes(container))


def test_cxh_rejects_wrong_magic():
    container = bytearray(create_cxh("BANANA"))
    container[0:3] = b"BAD"
    with pytest.raises(CXHError, match="magic"):
        parse_cxh(bytes(container))


def test_cxh_rejects_truncated_container():
    container = create_cxh("BANANA")
    with pytest.raises(CXHError):
        parse_cxh(container[:-2])
