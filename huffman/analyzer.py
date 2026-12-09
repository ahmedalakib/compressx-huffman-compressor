from huffman.frequency import calculate_frequency
from huffman.tree import build_huffman_tree
from huffman.codes import generate_codes
from huffman.encoder import encode_text
from huffman.decoder import decode_bits


def analyze_text(text: str) -> dict:
    frequency = calculate_frequency(text)
    root, merge_events = build_huffman_tree(frequency)
    codes = generate_codes(root)
    encoded_bits = encode_text(text, codes, root)
    decoded_text = decode_bits(encoded_bits, root)

    original_bytes = len(text.encode("utf-8"))
    original_bits = original_bytes * 8
    payload_bits = sum(frequency[symbol] * len(codes[symbol]) for symbol in frequency)

    if original_bits == 0:
        payload_ratio = None
        space_saved_payload = None
    else:
        payload_ratio = round(100 * payload_bits / original_bits, 2)
        space_saved_payload = round(100 * (original_bits - payload_bits) / original_bits, 2)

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
        "round_trip_valid": decoded_text == text,
        "tree": root.to_dict() if root is not None else None,
        "merge_events": merge_events,
        "symbols": len(frequency),
    }
