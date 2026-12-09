from huffman.min_heap import MinHeap, Node


def build_huffman_tree(frequencies, heap=None):
    if not isinstance(frequencies, dict):
        raise TypeError("frequencies must be a dictionary")
    if heap is None:
        heap = MinHeap()
    if not isinstance(heap, MinHeap):
        raise TypeError("heap must be a MinHeap")
    if not heap.is_empty():
        raise ValueError("heap must be empty before building a tree")

    sequence = 0
    for symbol, frequency in sorted(frequencies.items(), key=lambda item: repr(item[0])):
        if not isinstance(symbol, str) or len(symbol) != 1:
            raise ValueError("frequency keys must be one-character Unicode symbols")
        if not isinstance(frequency, int) or isinstance(frequency, bool) or frequency <= 0:
            raise ValueError("frequencies must be positive integers")
        heap.insert(Node(symbol=symbol, frequency=frequency, order=sequence))
        sequence += 1

    if heap.is_empty():
        return None, []

    events = []
    while len(heap) > 1:
        left = heap.extract_min()
        right = heap.extract_min()
        parent = Node(
            symbol=None,
            frequency=left.frequency + right.frequency,
            order=sequence,
        )
        sequence += 1
        parent.left = left
        parent.right = right
        heap.insert(parent)
        events.append(
            {
                "left_symbol": left.symbol,
                "right_symbol": right.symbol,
                "left_frequency": left.frequency,
                "right_frequency": right.frequency,
                "merged_frequency": parent.frequency,
                "left": left.to_dict(),
                "right": right.to_dict(),
                "parent": parent.to_dict(),
            }
        )

    return heap.extract_min(), events
