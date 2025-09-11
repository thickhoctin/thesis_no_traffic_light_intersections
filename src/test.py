import utils as u
import unittest
import sys


class TestDict(unittest.TestCase):
    def test_add(self):
        d1 = u.Dict(a=1, b=2)
        d2 = u.Dict(b=3, c=4)
        d3 = d1 + d2
        self.assertEqual(d3, u.Dict(a=1, b=3, c=4))

    def test_merge(self):
        d = u.Dict(a=1)
        d.merge({'b': 2}, c=3)
        self.assertEqual(d, u.Dict(a=1, b=2, c=3))

    def test_filter(self):
        d = u.Dict(a=1, b=2, c=3)
        d_filtered = d.filter(['a', 'c'])
        self.assertEqual(d_filtered, u.Dict(a=1, c=3))

    def test_map_function(self):
        d = u.Dict(a=1, b=2)
        d_mapped = d.map(lambda x: x * 10)
        self.assertEqual(d_mapped, u.Dict(a=10, b=20))

    def test_map_dict(self):
        d = u.Dict(a='x', b='y')
        mapper = {'x': 100, 'y': 200}
        d_mapped = d.map(mapper)
        self.assertEqual(d_mapped, u.Dict(a=100, b=200))


if __name__ == '__main__':
    unittest.main()