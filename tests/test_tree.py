from huffman.min_heap import MinHeap
from huffman.tree import build_huffman_tree


def test_empty_tree():
    root, events = build_huffman_tree({})
    assert root is None
    assert events == []


def test_banana_round_trip_tree():
    root, events = build_huffman_tree({"B": 1, "A": 3, "N": 2})
    assert root.frequency == 6
    assert len(events) == 2
    assert root.left.frequency == 3
    assert root.right.frequency == 3


def test_equal_frequencies_are_deterministic():
    root1, events1 = build_huffman_tree({"F": 1, "E": 1, "D": 1, "C": 1, "B": 1, "A": 1})
    root2, events2 = build_huffman_tree({"A": 1, "B": 1, "C": 1, "D": 1, "E": 1, "F": 1})
    assert root1.to_dict() == root2.to_dict()
    assert [event["merged_frequency"] for event in events1] == [event["merged_frequency"] for event in events2]
