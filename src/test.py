import utils as u
import unittest
import sys
import os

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

class TestNamespace(unittest.TestCase):
    def test_var_unvar(self):
        ns = u.Namespace()
        ns.var('a', b=2, c=3)
        self.assertEqual(ns, u.Dict(a=True, b=2, c=3))
        ns.unvar('a', 'b')
        self.assertEqual(ns, u.Dict(c=3))
    def test_setdefault(self):
        ns = u.Namespace(a=1)
        ns.setdefault(b=2, c=3)
        self.assertEqual(ns, u.Dict(a=1, b=2, c=3))
        ns.setdefault(a=10, b=20)
        self.assertEqual(ns, u.Dict(a=1, b=2, c=3))  # a and b should not change

class TestPath(unittest.TestCase):
    def test_env(self):
        os.environ['TEST_PATH'] = '/tmp/test'
        path = u.Path.env('TEST_PATH')
        self.assertIsInstance(path, u.Path)
        self.assertEqual(str(path), '/tmp/test')

    def test_up(self):
        path = u.Path('/tmp/test/file.txt')
        self.assertEqual(str(path._up), '/tmp/test')

    def test_real(self):
        path = u.Path('~/test')
        expected = os.path.realpath(os.path.expanduser('~/test'))
        self.assertEqual(str(path._real), expected)

    def test_save_bytes(self):
        path = u.Path('/tmp/test_file.bin')
        data = b'hello world'
        path.save_bytes(data)
        with open('/tmp/test_file.bin', 'rb') as f:
            content = f.read()
        self.assertEqual(content, data)
        os.remove('/tmp/test_file.bin')
    def test_str(self):
        path = u.Path('/tmp/test')
        self.assertEqual(path._, '/tmp/test')

class TestUtilsFunction(unittest.TestCase):
    def test_recure(self):
        obj = [1, 2, [3, 4], {'a': 5, 'b': [6, 7]}]
        result = u.recure(obj, lambda x: x * 10 if isinstance(x, int) else x)
        expected = [10, 20, [30, 40], {'a': 50, 'b': [60, 70]}]
        self.assertEqual(result, expected)

    def test_format_yaml(self):
        d = u.Dict(path=u.Path('/some/path'), nested=u.Dict(a=1, b=2))
        yaml_str = u.format_yaml(d)
        expected_str = "nested:\n  a: 1\n  b: 2\npath: /some/path\n"
        self.assertEqual(yaml_str, expected_str)

if __name__ == '__main__':
    unittest.main(verbosity=2)