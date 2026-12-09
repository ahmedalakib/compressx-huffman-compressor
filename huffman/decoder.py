from huffman.min_heap import Node


def decode_bits(encoded_bits: str, root: Node) -> str:
    if not isinstance(encoded_bits, str):
        raise TypeError("encoded_bits must be a string")
    if any(bit not in "01" for bit in encoded_bits):
        raise ValueError("encoded bitstream may contain only 0 and 1")
    if root is None:
        if encoded_bits:
            raise ValueError("a non-empty bitstream cannot decode with an empty tree")
        return ""
    if not isinstance(root, Node):
        raise TypeError("root must be a Node")

    if root.is_leaf():
        if any(bit != "0" for bit in encoded_bits):
            raise ValueError("one-symbol input may only use 0 bits")
        return root.symbol * len(encoded_bits)

    decoded = []
    node = root
    for bit in encoded_bits:
        node = node.left if bit == "0" else node.right
        if node is None:
            raise ValueError("encoded bitstream follows an invalid Huffman path")
        if node.is_leaf():
            decoded.append(node.symbol)
            node = root

    if node is not root:
        raise ValueError("encoded bitstream ends in the middle of a Huffman code")
    return "".join(decoded)
