import scipy.signal
from gymnasium.spaces import Box, Discrete

from utils import *

class NamedArrays(dict):
    def __init__(self, dict_of_arrays={}, **kwargs):
        kwargs.update(dict_of_arrays)
        super().__init__(**kwargs)

    def __getattr__(self, key):
        if key in self.__dict__:
            return self.__dict__[key]
        return self[key]
    
    def __setattr__(self, key, value):
        self[key] = value

    def __getitem__(self, key):
        if isinstance(key, (slice, int, np.ndarray, list)):
            return type(self)((key_, arr[key_]) for key_, arr in self.items())
        return super().__getitem__(key)
    
    def __setitem__(self, key, value):
        if isinstance(key, (slice, int, np.ndarray, list)):
            if isinstance(value, dict):
                for vkey, vval in value.items():
                    self[vkey][key] = vval
            else:
                for key_, arr in self.items():
                    arr[key_] = value
        else:
            super().__setitem__(key, value)
    
    def append(self, *args, **kwargs):
        for key, val in itertools.chain(args, kwargs.items()):
            if isinstance(val, dict):
                self.setdefault(key, type(self)()).append(**val)
            else:
                self.setdefault(key, []).append(val) 