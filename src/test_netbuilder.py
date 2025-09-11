import os
import unittest
import netbuilder as nb 
import numpy as np


class TestNetElement(unittest.TestCase):
    def test_creation(self):
        ne = nb.NetElement('edge', id='1', fromNode='A', toNode='B')
        self.assertEqual(ne._name, 'edge')
        self.assertEqual(ne.id, '1')
        self.assertEqual(ne.fromNode, 'A')
        self.assertEqual(ne.toNode, 'B')
    
    def test_list_behavior(self):
        ne = nb.NetElement('edge', 'child1', 'child2', id='1', fromNode='A', toNode='B')
        self.assertEqual(len(ne), 2)
        self.assertEqual(ne[0], 'child1')
        self.assertEqual(ne[1], 'child2')
    
    def test_dict_behavior(self):
        ne = nb.NetElement('edge', id='1', fromNode='A', toNode='B')
        self.assertIn('id', ne.keys)
        self.assertIn('fromNode', ne.keys)
        self.assertIn('toNode', ne.keys)
        self.assertEqual(ne['id'], '1')
        self.assertEqual(ne['fromNode'], 'A')
        self.assertEqual(ne['toNode'], 'B')
    
    def test_getattr(self):
        ne = nb.NetElement('edge', id='1', fromNode='A', toNode='B')
        self.assertEqual(ne.id, '1')
        self.assertEqual(ne.fromNode, 'A')
        self.assertEqual(ne.toNode, 'B')
        with self.assertRaises(AttributeError):
            _ = ne.array_struct  # should raise AttributeError

class TestNetBuilder(unittest.TestCase):
    def test_initialization(self):
        nbuilder = nb.NetBuilder()
        self.assertEqual(nbuilder.nodes, {})
        self.assertEqual(nbuilder.edges, {})
        self.assertEqual(nbuilder.connections, {})
        self.assertEqual(nbuilder.additionals, [])
    def test_add_node(self):    
        nbuilder = nb.NetBuilder()
        self.c = nb.Namespace(n_rows=2, n_cols=2, length=10)
        xys = np.array(np.ones((self.c.n_rows + 2, self.c.n_cols + 2)).nonzero()).T * self.c.length
        node_infos = [nb.Namespace(x=x, y=y, type='priority') for y, x in xys]
        nodes = nbuilder.add_node(node_infos)
        
        # 3. Assertions to verify correct behavior
        # A. Check the return type and dimensions
        self.assertIsInstance(nodes, np.ndarray, "Return value should be a NumPy array.")
        self.assertEqual(nodes.shape, ((self.c.n_rows + 2) * (self.c.n_cols + 2),), 
                         "The returned array should be flat with the correct number of elements.")
        
        # B. Check the contents of the returned array
        self.assertIsInstance(nodes[0], nb.NetElement, "Array elements should be NetElement objects.")
        self.assertEqual(nodes[0].id, "n_0.0", "The first node ID should be correctly assigned.")
        # self.assertEqual(nodes[1].id, "n_0.10", "A subsequent node ID should be correct.")

        # C. Check the state of the builder's internal dictionary
        self.assertEqual(len(nbuilder.nodes), len(node_infos), 
                         "All nodes should have been added to the internal dictionary.")
        self.assertIn("n_10.10", nbuilder.nodes, "A specific node ID should be in the dictionary.")
        
        
        # D. Verify a specific node's attributes
        sample_node = nbuilder.nodes["n_10.10"]
        self.assertEqual(sample_node.__getattr__('x'), 10, "Node x-coordinate is incorrect.")
        self.assertEqual(sample_node.__getattr__('y'), 10, "Node y-coordinate is incorrect.")
        self.assertEqual(sample_node.__getattr__('type'), 'priority', "Node type is incorrect.")


if __name__ == '__main__':
    print("Running tests...")
    unittest.main(verbosity=2)