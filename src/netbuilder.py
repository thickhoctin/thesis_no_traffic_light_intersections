import traci
from traci.exceptions import FatalTraCIError, TraCIException
import sumolib
import os
import sys
from lxml.etree import Element, tostring, XMLParser
from xml.etree import ElementTree
import netbuilder_utils as nu
import subprocess
import utils as u
import numpy as np




#-------------------------Constants and variables-----------------
# Vehicle colors
WHITE = (255,255,255)
RED = (255,0,0)
GREEN = (0,255,0)
BLUE = (0,0,255) # autonomous vehicle color





#-------------------------------------------------------

class NetElement(list):
    root_args = dict(nsmap= dict())
    def __init__(self, _name, *args, **kwargs):
        self._name = _name
        super().__init__(args)
        self._dict = kwargs

    @property
    def keys(self):
        return self._dict.keys()

    def values(self):
        return self._dict.values()
    
    def items(self):
        return self._dict.items()    

    def __getitem__(self, key):
        # if key is int or slice, use list's __getitem__
        if isinstance(key, (int, slice)):
            return super().__getitem__(key)
        # else, use dict's __getitem__
        return self._dict.__getitem__(key)    
    
    def __getattr__(self, key):
        # prevent access to 'array_struct'
        if key == 'array_struct':
            raise AttributeError
        # if key is in dict, return its value
        elif key in ['_dict', '_name']:
            return self.__dict__[key]    
        else:
            return self[key]

    def __setattr__(self, key, value):
        # prevent setting 'array_struct'
        if key == 'array_struct':
            raise AttributeError
        # if key is in dict, set its value
        elif key in ['_dict', '_name']:
            self.__dict__[key] = value
        else:
            self[key] = value

    def __repr__(self):
        return self.tostring().decode()

    def to_element(self, root = True):
        # create XML element with attributes from dict and child elements from list
        element = Element(
            self._name, 
            attrib = {key: nu.val_to_str(val) for key, val in self.items()}, 
            **(NetElement.root_args if root else {})
            )
        element.extend([item.to_element(root = False) for item in self if isinstance(item, NetElement)])
        return element
     
    def to_string(self):
        return tostring(self.to_element(), encoding='utf-8', xml_declaration=True)
    
    #TO DO
    # def to_path(self, path):
    #     path.save_bytes(self.to_string())
    def children(self, tag):
        return [item for item in self if item._name == tag]

    @classmethod
    def from_element(cls, element):
        # create NetElement from XML element
        return NetElement(
            element.tag,
            *(cls.from_element(child) for child in element),
            **element.attrib
        )

    @classmethod
    def from_string(cls, string):
        # create NetElement from XML string
        return cls.from_element(ElementTree.fromstring(string))


class Namespace(u.Namespace):
    @classmethod
    def format(cls, x):
        def helper(x):
            if isinstance(x, Entity):
                return f"{type(x).__name__}('{x.id}')"
            elif isinstance(x, (list, tuple, np.ndarray, set)):
                return [helper(i) for i in x]
            elif isinstance(x, dict):
                return {helper(key): helper(val) for key, val in x.items()}
            return x
        return u.format_yaml(helper(x))
    
class NetBuilder:
    def __init__(self):
        self.node = {} # dict of nodes
        self.edge = {} # dict of edges
        self.connection = {} # dict of connections
        self.additional = [] # list of additional elements

    def add_node(self, node_infos):
        nodes = [NetElement('node', **node.setdefaults(id = f'n_{node.x}.{node.y}')) for node in node_infos]
        self.nodes.update((node.id, node) for node in nodes)
        ret = np.empty(len(nodes), dtype=object)
        #convert to numpy array
        for i, node in enumerate(nodes):
            ret[i] = node
        return ret
#Test code
if __name__ == "__main__":

    # #Test NetElement
    # element = NetElement("test", 100, "data", True, size=25, color="blue")
    # print(element.to_string())

    # #Test NetBuilder
    c = 3
    xys = np.array(np.ones((c.n_rows + 2, c.n_cols + 2)).nonzero()).T * c.length
    print(f'xys: {xys}')
    nb = NetBuilder()
    nb.add_node( [Namespace(x=x, y=y, type='priority') for y, x in xys])
    print(nb)
