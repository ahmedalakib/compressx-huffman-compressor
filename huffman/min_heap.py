class Node:
    def __init__(self, symbol=None, frequency=0, order=0):
        self.symbol = symbol
        self.frequency = frequency
        self.order = order
        self.left = None
        self.right = None

    def is_leaf(self):
        return self.left is None and self.right is None

    def to_dict(self):
        return {
            "symbol": self.symbol,
            "frequency": self.frequency,
            "order": self.order,
            "left": self.left.to_dict() if self.left is not None else None,
            "right": self.right.to_dict() if self.right is not None else None,
        }


class MinHeap:
    def __init__(self):
        self._items = []

    @staticmethod
    def _less_than(left: Node, right: Node) -> bool:
        return (left.frequency, left.order) < (right.frequency, right.order)

    def insert(self, node: Node) -> None:
        if not isinstance(node, Node):
            raise TypeError("node must be a Node")
        self._items.append(node)
        self.heapify_up(len(self._items) - 1)

    def extract_min(self) -> Node:
        if self.is_empty():
            raise IndexError("cannot extract from an empty heap")

        minimum = self._items[0]
        last = self._items.pop()
        if self._items:
            self._items[0] = last
            self.heapify_down(0)
        return minimum

    def peek(self):
        if self.is_empty():
            return None
        return self._items[0]

    def heapify_up(self, index: int) -> None:
        while index > 0:
            parent = (index - 1) // 2
            if not self._less_than(self._items[index], self._items[parent]):
                break
            self._items[index], self._items[parent] = self._items[parent], self._items[index]
            index = parent

    def heapify_down(self, index: int) -> None:
        length = len(self._items)
        while True:
            left = 2 * index + 1
            right = 2 * index + 2
            smallest = index

            if left < length and self._less_than(self._items[left], self._items[smallest]):
                smallest = left
            if right < length and self._less_than(self._items[right], self._items[smallest]):
                smallest = right
            if smallest == index:
                return

            self._items[index], self._items[smallest] = self._items[smallest], self._items[index]
            index = smallest

    def __len__(self):
        return len(self._items)

    def is_empty(self):
        return len(self._items) == 0
