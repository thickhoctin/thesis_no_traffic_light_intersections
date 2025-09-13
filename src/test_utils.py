import utils as u
import unittest
import sys
import os

class TestDict(unittest.TestCase):
    def test_instance(self):
        d = u.Dict(a=1, b=2)
        self.assertIsInstance(d, dict)
        self.assertEqual(d, {'a': 1, 'b': 2})

    def test_add(self):
        d1 = u.Dict(a=1, b=2)
        d2 = u.Dict(b=3, c=4)
        d3 = d1 + d2
        self.assertEqual(d3, u.Dict(a=1, b=3, c=4))
        self.assertIsInstance(d3, dict)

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
    def setUp(self):
        self.ns = u.Namespace()

    def test_ns_instance(self):
        self.assertIsInstance(self.ns, dict)

    def test_var_with_strings(self):
        """Test var method with positional string arguments."""
        self.ns.var("verbose", "debug")
        self.assertEqual(self.ns, {'verbose': True, 'debug': True})
    
    def test_var_with_dicts(self):
        """Test var method with dictionary arguments."""
        self.ns.var({"key1": "value1", "key2": 123})
        self.assertIsInstance(self.ns, dict)
        self.assertEqual(self.ns, {'key1': 'value1', 'key2': 123})

    def test_var_with_kwargs(self):
        """Test var method with keyword arguments."""
        self.ns.var(count=5, name="test")
        self.assertEqual(self.ns, {'count': 5, 'name': 'test'})
        
    def test_var_with_mixed_args(self):
        """Test var method with a mix of all argument types."""
        self.ns.var("flag", {"a": 1}, b=2)
        self.assertEqual(self.ns, {'flag': True, 'a': 1, 'b': 2})
        self.assertIsInstance(self.ns, dict)

    def test_unvar(self):
        """Test unvar method to remove variables."""
        self.ns.var("a", "b", "c")
        self.ns.unvar("a", "c")
        self.assertEqual(self.ns, {'b': True})
        
    def test_setdefaults_new_keys(self):
        """Test setdefaults adds new keys without overwriting existing ones."""
        self.ns.var("a")
        self.ns.setdefaults("b", c=3)
        self.assertEqual(self.ns, {'a': True, 'b': True, 'c': 3})
    
    def test_setdefaults_existing_keys_ignored(self):
        """Test setdefaults ignores existing keys."""
        self.ns.var("a", b=2)
        self.ns.setdefaults("a", b=4, c=3)
        self.assertEqual(self.ns, {'a': True, 'b': 2, 'c': 3})
        
    def test_setdefaults_returns_dict(self):
        """Test setdefaults returns a dictionary."""
        result = self.ns.setdefaults("a")
        self.assertIsInstance(result, dict)
        self.assertEqual(result, self.ns)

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

    def test_join(self):
        path = u.Path('/tmp') / 'test' / 'file.txt'
        self.assertEqual(str(path), '/tmp/test/file.txt')
    


class TestPathAddition(unittest.TestCase):

    def setUp(self):
        """Set up Path objects for testing."""
        self.base_path = u.Path("C:/Users/Documents")
        self.sub_path_str = "/project/data.txt"
        self.sub_path_obj = u.Path("/project/data.txt")

    def test_add_with_string(self):
        """Test adding a Path object and a string."""
        new_path = self.base_path + self.sub_path_str
        expected_path = u.Path("C:/Users/Documents/project/data.txt")
        
        self.assertEqual(new_path, expected_path)
        self.assertIsInstance(new_path, u.Path)

    def test_add_with_path_object(self):
        """Test adding two Path objects."""
        new_path = self.base_path + self.sub_path_obj
        expected_path = u.Path("C:/Users/Documents/project/data.txt")

        self.assertEqual(new_path, expected_path)
        self.assertIsInstance(new_path, u.Path)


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

    def test_flatten(self):
        obj = [[1, 2], [3, 4], [5]]
        result = u.flatten(obj)
        expected = [1, 2, 3, 4, 5]
        self.assertEqual(result, expected)

    def test_diff(self):
        result = u.dif(True, a=1, b=2)
        self.assertEqual(result, {'a': 1, 'b': 2})
        result = u.dif(False, a=1, b=2)
        self.assertEqual(result, {})

if __name__ == '__main__':
    unittest.main(verbosity=2)