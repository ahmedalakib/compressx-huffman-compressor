from collections import Counter


def calculate_frequency(text: str) -> dict[str, int]:
    if not isinstance(text, str):
        raise TypeError("text must be a string")
    return dict(Counter(text))

