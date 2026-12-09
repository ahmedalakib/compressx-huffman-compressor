import gzip
import math
import zlib

from huffman.frequency import calculate_frequency
from huffman.tree import build_huffman_tree
from huffman.codes import generate_codes
from huffman.encoder import encode_text
from huffman.decoder import decode_bits


def _compute_entropy(frequency: dict[str, int], total_symbols: int) -> float:
    if total_symbols <= 0 or not frequency:
        return 0.0
    entropy = 0.0
    for count in frequency.values():
        p = count / total_symbols
        if p > 0:
            entropy -= p * math.log2(p)
    return entropy


def analyze_text(text: str) -> dict:
    frequency = calculate_frequency(text)
    root, merge_events = build_huffman_tree(frequency)
    codes = generate_codes(root)
    encoded_bits = encode_text(text, codes, root)
    decoded_text = decode_bits(encoded_bits, root)

    text_bytes = text.encode("utf-8")
    original_bytes = len(text_bytes)
    original_bits = original_bytes * 8
    total_symbols = len(text)
    payload_bits = sum(frequency[symbol] * len(codes[symbol]) for symbol in frequency)

    entropy = _compute_entropy(frequency, total_symbols)
    avg_bits = (payload_bits / total_symbols) if total_symbols > 0 else 0.0
    if total_symbols == 0:
        efficiency = None
    elif len(frequency) == 1:
        efficiency = 100.0 if avg_bits > 0 else None
    elif avg_bits > 0:
        efficiency = round(min(100.0, 100.0 * entropy / avg_bits), 2)
    else:
        efficiency = None

    zlib_bytes = len(zlib.compress(text_bytes)) if original_bytes > 0 else 0
    gzip_bytes = len(gzip.compress(text_bytes)) if original_bytes > 0 else 0

    if original_bits == 0:
        payload_ratio = None
        space_saved_payload = None
        zlib_ratio = None
        gzip_ratio = None
    else:
        payload_ratio = round(100 * payload_bits / original_bits, 2)
        space_saved_payload = round(100 * (original_bits - payload_bits) / original_bits, 2)
        zlib_ratio = round(100 * zlib_bytes / original_bytes, 2)
        gzip_ratio = round(100 * gzip_bytes / original_bytes, 2)

    return {
        "success": True,
        "original_text": text,
        "frequency": frequency,
        "codes": codes,
        "encoded_bits": encoded_bits,
        "decoded_text": decoded_text,
        "original_bytes": original_bytes,
        "original_bits": original_bits,
        "payload_bits": payload_bits,
        "container_bits": None,
        "payload_ratio_percent": payload_ratio,
        "file_ratio_percent": None,
        "space_saved_payload_percent": space_saved_payload,
        "shannon_entropy": round(entropy, 4),
        "avg_bits_per_symbol": round(avg_bits, 4),
        "efficiency_percent": efficiency,
        "zlib_bytes": zlib_bytes,
        "zlib_ratio_percent": zlib_ratio,
        "gzip_bytes": gzip_bytes,
        "gzip_ratio_percent": gzip_ratio,
        "round_trip_valid": decoded_text == text,
        "tree": root.to_dict() if root is not None else None,
        "merge_events": merge_events,
        "symbols": len(frequency),
    }
