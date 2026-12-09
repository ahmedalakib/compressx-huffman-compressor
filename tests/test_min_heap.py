import pytest

from huffman.min_heap import MinHeap, Node


def test_heap_extracts_minimum_in_order():
    heap = MinHeap()
    heap.insert(Node("C", 3, 2))
    heap.insert(Node("A", 1, 0))
    heap.insert(Node("B", 2, 1))

    assert heap.extract_min().symbol == "A"
    assert heap.extract_min().symbol == "B"
    assert heap.extract_min().symbol == "C"


def test_heap_equal_frequency_uses_order():
    heap = MinHeap()
    heap.insert(Node("B", 1, 1))
    heap.insert(Node("A", 1, 0))

    assert heap.extract_min().symbol == "A"
    assert heap.peek().symbol == "B"


def test_peek_empty_and_extract_empty():
    heap = MinHeap()
    assert heap.peek() is None
    assert len(heap) == 0
    assert heap.is_empty()
    with pytest.raises(IndexError):
        heap.extract_min()

