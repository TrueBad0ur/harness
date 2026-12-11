import pytest
from src.utils import chunks


class TestChunks:
    def test_basic_split(self):
        assert list(chunks([1, 2, 3, 4, 5], 2)) == [[1, 2], [3, 4], [5]]

    def test_exact_division(self):
        assert list(chunks([1, 2, 3, 4], 2)) == [[1, 2], [3, 4]]

    def test_single_item(self):
        assert list(chunks([1], 2)) == [[1]]

    def test_larger_than_list(self):
        assert list(chunks([1, 2], 5)) == [[1, 2]]

    def test_empty_list(self):
        assert list(chunks([], 3)) == []

    def test_size_one(self):
        assert list(chunks([1, 2, 3], 1)) == [[1], [2], [3]]

    def test_string_items(self):
        assert list(chunks(["a", "b", "c"], 2)) == [["a", "b"], ["c"]]
