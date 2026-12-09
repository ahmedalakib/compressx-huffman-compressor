from huffman.min_heap import Node


def generate_codes(root):
    if root is None:
        return {}
    if not isinstance(root, Node):
        raise TypeError("root must be a Node")

    codes = {}

    def visit(node, prefix):
        if node.is_leaf():
            codes[node.symbol] = prefix or "0"
            return
        if node.left is not None:
            visit(node.left, prefix + "0")
        if node.right is not None:
            visit(node.right, prefix + "1")

    visit(root, "")
    validate_prefix_free(codes)
    return codes


def validate_prefix_free(codes: dict[str, str]) -> bool:
    words = list(codes.values())
    for index, word in enumerate(words):
        if not isinstance(word, str) or any(bit not in "01" for bit in word):
            raise ValueError("codewords must contain only 0 and 1")
        for other_index, other in enumerate(words):
            if index != other_index and other.startswith(word):
                raise ValueError("generated codes are not prefix-free")
    return True
