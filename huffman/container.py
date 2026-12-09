import binascii
import struct

from huffman.codes import generate_codes
from huffman.decoder import decode_bits
from huffman.frequency import calculate_frequency
from huffman.tree import build_huffman_tree


MAGIC = b"CXH"
VERSION_1 = 1
VERSION_2 = 2
VERSION = VERSION_2
FLAGS_UTF8 = 1
FLAGS_BYTES = 2
HEADER_V1 = struct.Struct(">3sBBIQIQBI")
HEADER_V2 = struct.Struct(">3sBBI")  # magic, version, flags, checksum
MAX_CONTAINER_INPUT_BYTES = 10 * 1024 * 1024


class CXHError(ValueError):
    pass


def _encode_varint(value: int) -> bytes:
    if value < 0:
        raise CXHError("varint value cannot be negative")
    out = bytearray()
    while True:
        byte = value & 0x7F
        value >>= 7
        if value:
            out.append(byte | 0x80)
        else:
            out.append(byte)
            break
    return bytes(out)


def _decode_varint(data: bytes, offset: int) -> tuple[int, int]:
    result = 0
    shift = 0
    while offset < len(data):
        byte = data[offset]
        offset += 1
        result |= (byte & 0x7F) << shift
        if not (byte & 0x80):
            return result, offset
        shift += 7
        if shift > 63:
            raise CXHError("varint overflow in CXH metadata")
    raise CXHError("truncated varint in CXH metadata")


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


def create_cxh_v1(text: str) -> bytes:
    if not isinstance(text, str):
        raise CXHError("text must be a string")

    text_bytes = text.encode("utf-8")
    if len(text_bytes) > MAX_CONTAINER_INPUT_BYTES:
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

    header_without_checksum = HEADER_V1.pack(
        MAGIC,
        VERSION_1,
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
    header = HEADER_V1.pack(
        MAGIC,
        VERSION_1,
        FLAGS_UTF8,
        len(frequencies),
        len(text),
        len(frequencies),
        len(encoded_bits),
        padding,
        checksum,
    )
    return header + body


def create_cxh(text: str) -> bytes:
    if not isinstance(text, str):
        raise CXHError("text must be a string")

    text_bytes = text.encode("utf-8")
    if len(text_bytes) > MAX_CONTAINER_INPUT_BYTES:
        raise CXHError("text exceeds the 10 MiB container limit")

    frequencies = calculate_frequency(text)
    root, _ = build_huffman_tree(frequencies)
    codes = generate_codes(root)
    from huffman.encoder import encode_text
    encoded_bits = encode_text(text, codes, root)
    payload, _padding = pack_payload(encoded_bits)

    meta = bytearray()
    meta.extend(_encode_varint(len(frequencies)))
    meta.extend(_encode_varint(len(text)))
    meta.extend(_encode_varint(len(encoded_bits)))

    for symbol in sorted(frequencies, key=lambda value: repr(value)):
        symbol_bytes = symbol.encode("utf-8")
        if len(symbol_bytes) > 65535:
            raise CXHError("a Unicode symbol is too large")
        meta.extend(_encode_varint(len(symbol_bytes)))
        meta.extend(symbol_bytes)
        meta.extend(_encode_varint(frequencies[symbol]))

    body = bytes(meta) + payload
    header_zero = HEADER_V2.pack(MAGIC, VERSION_2, FLAGS_UTF8, 0)
    checksum = binascii.crc32(header_zero + body) & 0xffffffff
    header = HEADER_V2.pack(MAGIC, VERSION_2, FLAGS_UTF8, checksum)
    return header + body


def create_cxh_bytes(raw_bytes: bytes) -> bytes:
    if not isinstance(raw_bytes, (bytes, bytearray)):
        raise CXHError("raw_bytes must be bytes")
    raw_bytes = bytes(raw_bytes)
    if len(raw_bytes) > MAX_CONTAINER_INPUT_BYTES:
        raise CXHError("file exceeds the 10 MiB container limit")

    latin_text = raw_bytes.decode("latin-1")
    frequencies = calculate_frequency(latin_text)
    root, _ = build_huffman_tree(frequencies)
    codes = generate_codes(root)
    from huffman.encoder import encode_text
    encoded_bits = encode_text(latin_text, codes, root)
    payload, _padding = pack_payload(encoded_bits)

    meta = bytearray()
    meta.extend(_encode_varint(len(frequencies)))
    meta.extend(_encode_varint(len(raw_bytes)))
    meta.extend(_encode_varint(len(encoded_bits)))

    for symbol in sorted(frequencies, key=lambda value: ord(value)):
        byte_val = symbol.encode("latin-1")
        meta.extend(_encode_varint(1))
        meta.extend(byte_val)
        meta.extend(_encode_varint(frequencies[symbol]))

    body = bytes(meta) + payload
    header_zero = HEADER_V2.pack(MAGIC, VERSION_2, FLAGS_BYTES, 0)
    checksum = binascii.crc32(header_zero + body) & 0xffffffff
    header = HEADER_V2.pack(MAGIC, VERSION_2, FLAGS_BYTES, checksum)
    return header + body


def _parse_cxh_v1(data: bytes) -> dict:
    if len(data) < HEADER_V1.size:
        raise CXHError("corrupt CXH header")

    fields = HEADER_V1.unpack(data[:HEADER_V1.size])
    magic, version, flags, symbol_count, original_symbol_count, frequency_count, payload_bits, padding, checksum = fields

    if flags != FLAGS_UTF8:
        raise CXHError("unsupported CXH encoding flags")
    if symbol_count > 65536:
        raise CXHError("too many symbols in CXH metadata")
    if symbol_count != frequency_count:
        raise CXHError("symbol and frequency counts do not match")
    if original_symbol_count > MAX_CONTAINER_INPUT_BYTES:
        raise CXHError("original symbol count exceeds the limit")
    if padding > 7:
        raise CXHError("invalid padding count")

    header_zero = HEADER_V1.pack(
        magic, version, flags, symbol_count, original_symbol_count,
        frequency_count, payload_bits, padding, 0,
    )
    actual_checksum = binascii.crc32(header_zero + data[HEADER_V1.size:]) & 0xffffffff
    if checksum != actual_checksum:
        raise CXHError("CXH checksum mismatch")

    offset = HEADER_V1.size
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


def _parse_cxh_v2(data: bytes) -> dict:
    if len(data) < HEADER_V2.size:
        raise CXHError("corrupt CXH header")

    magic, version, flags, checksum = HEADER_V2.unpack(data[:HEADER_V2.size])
    if flags not in (FLAGS_UTF8, FLAGS_BYTES):
        raise CXHError("unsupported CXH encoding flags")

    header_zero = HEADER_V2.pack(magic, version, flags, 0)
    actual_checksum = binascii.crc32(header_zero + data[HEADER_V2.size:]) & 0xffffffff
    if checksum != actual_checksum:
        raise CXHError("CXH checksum mismatch")

    offset = HEADER_V2.size
    symbol_count, offset = _decode_varint(data, offset)
    original_symbol_count, offset = _decode_varint(data, offset)
    payload_bits, offset = _decode_varint(data, offset)

    if symbol_count > 65536:
        raise CXHError("too many symbols in CXH metadata")
    if original_symbol_count > MAX_CONTAINER_INPUT_BYTES:
        raise CXHError("original symbol count exceeds the limit")

    frequencies = {}
    for _ in range(symbol_count):
        symbol_length, offset = _decode_varint(data, offset)
        if symbol_length == 0:
            raise CXHError("empty symbol in CXH metadata")
        if symbol_length > 65535 or offset + symbol_length > len(data):
            raise CXHError("truncated or oversized CXH symbol")
        raw_sym = data[offset:offset + symbol_length]
        offset += symbol_length
        if flags == FLAGS_UTF8:
            try:
                symbol = raw_sym.decode("utf-8")
            except UnicodeDecodeError as exc:
                raise CXHError("invalid UTF-8 symbol in CXH metadata") from exc
            if len(symbol) != 1 or symbol in frequencies:
                raise CXHError("CXH symbols must be unique Unicode code points")
        else:
            if len(raw_sym) != 1:
                raise CXHError("raw byte symbol must be 1 byte")
            symbol = chr(raw_sym[0])
            if symbol in frequencies:
                raise CXHError("CXH byte symbols must be unique")
        frequency, offset = _decode_varint(data, offset)
        if frequency == 0:
            raise CXHError("CXH frequencies must be positive")
        frequencies[symbol] = frequency

    if sum(frequencies.values()) != original_symbol_count:
        raise CXHError("CXH frequencies do not match original symbol count")

    payload = data[offset:]
    encoded_bits = unpack_payload(payload, payload_bits)
    root, _ = build_huffman_tree(frequencies)
    decoded = decode_bits(encoded_bits, root)
    padding = (-payload_bits) % 8

    result = {
        "frequency": frequencies,
        "original_symbol_count": original_symbol_count,
        "payload_bit_length": payload_bits,
        "padding_count": padding,
        "container_bytes": len(data),
        "version": version,
        "is_raw_bytes": flags == FLAGS_BYTES,
    }
    if flags == FLAGS_BYTES:
        result["raw_bytes"] = decoded.encode("latin-1")
        result["text"] = ""
    else:
        result["text"] = decoded
    return result


def parse_cxh(data: bytes) -> dict:
    if not isinstance(data, bytes):
        raise CXHError("CXH data must be bytes")
    if len(data) < 4:
        raise CXHError("corrupt CXH header")

    magic = data[:3]
    version = data[3]
    if magic != MAGIC:
        raise CXHError("invalid CXH magic signature")
    if version == VERSION_1:
        return _parse_cxh_v1(data)
    if version == VERSION_2:
        return _parse_cxh_v2(data)
    raise CXHError("unsupported CXH format version")
