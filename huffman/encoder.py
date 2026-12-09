from huffman.min_heap import Node


def encode_text(text: str, codes: dict[str, str], root=None) -> str:
    if not isinstance(text, str):
        raise TypeError("text must be a string")
    if not isinstance(codes, dict):
        raise TypeError("codes must be a dictionary")
    if text == "":
        return ""

    unknown = set(text) - set(codes)
    if unknown:
        raise ValueError("text contains symbols not present in the Huffman codes")

    try:
        return "".join(codes[symbol] for symbol in text)
    except KeyError as exc:
        raise ValueError("text contains a symbol without a code") from exc
