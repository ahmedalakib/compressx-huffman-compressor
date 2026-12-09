import binascii
import struct
from pathlib import Path

from huffman.codes import generate_codes
from huffman.decoder import decode_bits
from huffman.frequency import calculate_frequency
from huffman.tree import build_huffman_tree


MAGIC = b"CXH"
VERSION = 1
FLAGS_UTF8 = 1
HEADER = struct.Struct(">3sBBIQIQBI")
# magic, version, flags, symbol_count, original_symbol_count,
# frequency_count, payload_bit_length, padding_count, checksum


class CXHError(ValueError):
    pass


def pack_payload(encoded_bits: str) -> tuple[bytes, int]:
    if not isinstance(encoded_bits, str):
        raise CXHError("encoded payload must be a string")
    if any(bit not in "01" for bit in encoded_bits):
        raise CXHError("encoded payload may contain only 0 and 1")

    padding = (-len(encoded_bits)) % 8
    padded = encoded_bits + ("0" * padding)
    payload = bytearray()
    for index in range(0, len(padded), 8):
        payload.append(int(padded[index:index + 8], 2))
    return bytes(payload), padding


def unpack_payload(payload: bytes, payload_bit_length: int) -> str:
    if payload_bit_length < 0:
        raise CXHError("payload bit length cannot be negative")

    required_bytes = (payload_bit_length + 7) // 8
    if len(payload) != required_bytes:
        raise CXHError("packed payload length does not match payload bit length")

    bits = "".join(format(byte, "08b") for byte in payload)
    return bits[:payload_bit_length]


def create_cxh(text: str) -> bytes:
    if not isinstance(text, str):
        raise CXHError("text must be a string")

    text_bytes = text.encode("utf-8")
    if len(text_bytes) > 10 * 1024 * 1024:
        raise CXHError("text exceeds the 10 MiB container limit")

    frequencies = calculate_frequency(text)
    root, _ = build_huffman_tree(frequencies)
    codes = generate_codes(root)
    from huffman.encoder import encode_text
    encoded_bits = encode_text(text, codes, root)
    payload, padding = pack_payload(encoded_bits)

    frequency_bytes = bytearray()
    for symbol in sorted(frequencies, key=lambda value: repr(value)):
        symbol_bytes = symbol.encode("utf-8")
        if len(symbol_bytes) > 65535:
            raise CXHError("a Unicode symbol is too large")
        frequency_bytes.extend(struct.pack(">H", len(symbol_bytes)))
        frequency_bytes.extend(symbol_bytes)
        frequency_bytes.extend(struct.pack(">Q", frequencies[symbol]))

    header_without_checksum = HEADER.pack(
        MAGIC,
        VERSION,
        FLAGS_UTF8,
        len(frequencies),
        len(text),
        len(frequencies),
        len(encoded_bits),
        padding,
        0,
    )
    body = bytes(frequency_bytes) + payload
    checksum = binascii.crc32(header_without_checksum + body) & 0xffffffff
    header = HEADER.pack(
        MAGIC,
        VERSION,
        FLAGS_UTF8,
        len(frequencies),
        len(text),
        len(frequencies),
        len(encoded_bits),
        padding,
        checksum,
    )
    return header + body


def parse_cxh(data: bytes) -> dict:
    if not isinstance(data, bytes):
        raise CXHError("CXH data must be bytes")
    if len(data) < HEADER.size:
        raise CXHError("corrupt CXH header")

    fields = HEADER.unpack(data[:HEADER.size])
    magic, version, flags, symbol_count, original_symbol_count, frequency_count, payload_bits, padding, checksum = fields

    if magic != MAGIC:
        raise CXHError("invalid CXH magic signature")
    if version != VERSION:
        raise CXHError("unsupported CXH format version")
    if flags != FLAGS_UTF8:
        raise CXHError("unsupported CXH encoding flags")
    if symbol_count > 65536:
        raise CXHError("too many symbols in CXH metadata")
    if symbol_count != frequency_count:
        raise CXHError("symbol and frequency counts do not match")
    if original_symbol_count > 10 * 1024 * 1024:
        raise CXHError("original symbol count exceeds the limit")
    if padding > 7:
        raise CXHError("invalid padding count")

    header_zero = HEADER.pack(
        magic, version, flags, symbol_count, original_symbol_count,
        frequency_count, payload_bits, padding, 0,
    )
    actual_checksum = binascii.crc32(header_zero + data[HEADER.size:]) & 0xffffffff
    if checksum != actual_checksum:
        raise CXHError("CXH checksum mismatch")

    offset = HEADER.size
    frequencies = {}
    for _ in range(frequency_count):
        if offset + 2 > len(data):
            raise CXHError("truncated CXH frequency table")
        symbol_length = struct.unpack(">H", data[offset:offset + 2])[0]
        offset += 2
        if symbol_length == 0:
            raise CXHError("empty Unicode symbol in CXH metadata")
        if symbol_length > 65535 or offset + symbol_length + 8 > len(data):
            raise CXHError("truncated or oversized CXH symbol")
        try:
            symbol = data[offset:offset + symbol_length].decode("utf-8")
        except UnicodeDecodeError as exc:
            raise CXHError("invalid UTF-8 symbol in CXH metadata") from exc
        offset += symbol_length
        if len(symbol) != 1 or symbol in frequencies:
            raise CXHError("CXH symbols must be unique Unicode code points")
        frequency = struct.unpack(">Q", data[offset:offset + 8])[0]
        offset += 8
        if frequency == 0:
            raise CXHError("CXH frequencies must be positive")
        frequencies[symbol] = frequency

    if sum(frequencies.values()) != original_symbol_count:
        raise CXHError("CXH frequencies do not match original symbol count")

    payload = data[offset:]
    encoded_bits = unpack_payload(payload, payload_bits)
    root, _ = build_huffman_tree(frequencies)
    text = decode_bits(encoded_bits, root)

    return {
        "text": text,
        "frequency": frequencies,
        "original_symbol_count": original_symbol_count,
        "payload_bit_length": payload_bits,
        "padding_count": padding,
        "container_bytes": len(data),
        "version": version,
    }

