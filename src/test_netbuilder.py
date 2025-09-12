import os
import unittest
import netbuilder as nb 
import numpy as np
import utils as u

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
        self.assertEqual(nbuilder.additional, [])
    def test_add_nodes(self):    
        nbuilder = nb.NetBuilder()
        self.c = nb.Namespace(n_rows=2, n_cols=2, length=10)
        xys = np.array(np.ones((self.c.n_rows + 2, self.c.n_cols + 2)).nonzero()).T * self.c.length
        node_infos = [nb.Namespace(x=x, y=y, type='priority') for y, x in xys]
        nodes = nbuilder.add_nodes(node_infos)
        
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
        self.assertEqual(sample_node.x, 10, "Node x-coordinate is incorrect.")
        self.assertEqual(sample_node.y, 10, "Node y-coordinate is incorrect.")
        self.assertEqual(sample_node.type, 'priority', "Node type is incorrect.")

        
    def test_chain_method(self):
        """
        Test the core functionality of the chain method, verifying edges and routes.
        """
        # Setup
        self.builder = nb.NetBuilder()
        self.c = nb.Namespace(n_rows=2, n_cols=2, length=10)
        
        # Replicate the setup from the original code
        xys = np.array(np.ones((self.c.n_rows + 2, self.c.n_cols + 2)).nonzero()).T * self.c.length
        self.nodes = self.builder.add_nodes([nb.Namespace(x=x, y=y, type='priority') for y, x in xys]).reshape(self.c.n_rows + 2, self.c.n_cols + 2)

        # Use a specific chain from the grid (the first horizontal one)
        chain = self.nodes[0]
        
        route_id = 'r_test_chain'
        edge_attrs = dict(priority=1, speed='13.9')

        # Call the method being tested
        edges, connections, route = self.builder.chain(
            chain, 
            route_id=route_id, 
            edge_attrs=edge_attrs
        )
        
        # Assertions to verify correct behavior
        
        # A. Check the number of edges created
        self.assertEqual(len(edges), len(chain) - 1, "The number of created edges should be one less than the number of nodes.")
        
        # B. Check the attributes of a sample edge
        sample_edge = edges[0]
        self.assertIsInstance(sample_edge, nb.NetElement, "The returned object should be a NetElement.")
        self.assertEqual(sample_edge.speed, '13.9', "The speed attribute was not correctly set.")
        self.assertEqual(sample_edge.numLanes, 1, "The numLanes attribute was not correctly set.")
        
    def test_build_method(self):
        """
        Test the build method to ensure it returns the correct NetElement structure.
        """
        # Setup
        self.builder = nb.NetBuilder()
        self.c = nb.Namespace(n_rows=2, n_cols=2, length=10)
        
        # Replicate the setup from the original code
        xys = np.array(np.ones((self.c.n_rows + 2, self.c.n_cols + 2)).nonzero()).T * self.c.length
        self.nodes = self.builder.add_nodes([nb.Namespace(x=x, y=y, type='priority') for y, x in xys]).reshape(self.c.n_rows + 2, self.c.n_cols + 2)

        # Create a chain to add edges and connections
        chain = self.nodes[0]
        self.builder.chain(chain, route_id='r_test_build', edge_attrs=dict(priority=1, speed='13.9'))

        # Call the method being tested
        nodes_elem, edges_elem, connections_elem, *additional = self.builder.build()
        
        # Assertions to verify correct behavior
        
        # A. Check the types of returned elements
        self.assertIsInstance(nodes_elem, nb.NetElement, "Nodes element should be a NetElement.")
        self.assertIsInstance(edges_elem, nb.NetElement, "Edges element should be a NetElement.")
        self.assertIsInstance(connections_elem, nb.NetElement, "Connections element should be a NetElement.")
        
        # B. Check the names of the returned elements
        self.assertEqual(nodes_elem._name, 'nodes', "The name of the nodes element should be 'nodes'.")
        self.assertEqual(edges_elem._name, 'edges', "The name of the edges element should be 'edges'.")
        self.assertEqual(connections_elem._name, 'connections', "The name of the connections element should be 'connections'.")
        
        # C. Check that additionals contain the route
        self.assertTrue(any(add._name == 'route' for add in additional), "Additionals should contain a route element.")





if __name__ == '__main__':
    print("Running tests...")
    unittest.main(verbosity=2)