import pytest

from huffman.container import CXHError, create_cxh, create_cxh_v1, parse_cxh


@pytest.mark.parametrize("text", ["", "AAAAA", "BANANA", "বাংলা", "Hello 😀", " \n\t punctuation!?"])
def test_cxh_round_trip(text):
    container = create_cxh(text)
    parsed = parse_cxh(container)
    assert parsed["text"] == text
    assert parsed["container_bytes"] == len(container)
    assert parsed["version"] == 2


@pytest.mark.parametrize("text", ["", "AAAAA", "BANANA", "বাংলা", "Hello 😀"])
def test_cxh_v1_backward_compatibility(text):
    container_v1 = create_cxh_v1(text)
    parsed = parse_cxh(container_v1)
    assert parsed["text"] == text
    assert parsed["version"] == 1


def test_cxh_v2_is_smaller_than_v1():
    v1 = create_cxh_v1("BANANA")
    v2 = create_cxh("BANANA")
    assert len(v2) < len(v1)
    assert len(v2) <= 25


def test_cxh_header_rejects_corruption():
    container = bytearray(create_cxh("BANANA"))
    container[6] ^= 1
    with pytest.raises(CXHError, match="checksum"):
        parse_cxh(bytes(container))


def test_cxh_v1_rejects_corruption():
    container = bytearray(create_cxh_v1("BANANA"))
    container[-1] ^= 1
    with pytest.raises(CXHError, match="checksum"):
        parse_cxh(bytes(container))


def test_cxh_rejects_wrong_magic():
    container = bytearray(create_cxh("BANANA"))
    container[0:3] = b"BAD"
    with pytest.raises(CXHError, match="magic"):
        parse_cxh(bytes(container))


def test_cxh_rejects_unsupported_version():
    container = bytearray(create_cxh("BANANA"))
    container[3] = 99
    with pytest.raises(CXHError, match="version"):
        parse_cxh(bytes(container))


def test_cxh_rejects_truncated_container():
    container = create_cxh("BANANA")
    with pytest.raises(CXHError):
        parse_cxh(container[:-2])
