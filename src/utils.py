import subprocess, sys, os, re, tempfile, zipfile, gzip, io, shutil, string, random, itertools, pickle, json, yaml, gc, inspect
from collections import OrderedDict, defaultdict, Counter

class Dict(dict if sys.version_info.major == 3 and sys.version_info.minor >= 6 else OrderedDict):
    def __add__(self, dict):
        return Dict(**self).merge(dict)
    
    def merge(self, *dict, **kwargs):
        for d in dict:
            self.update(d)
        self.update(kwargs)
        return self

    def filter(self, keys):
        try: 
            keys = set(keys) # try to convert to set for faster lookup
            return Dict((key, val) for key, val in self.items() if key in keys)
        except TypeError:
            return Dict((key, val) for key, val in self.items() if keys(key, val))
        
    def map(self, mapper):
        if callable(mapper): # if mapper is a function, apply it to each key-value pair
            return Dict((key, mapper(val)) for key, val in self.items())
        else: # if mapper is a dict, replace keys with their corresponding values
            return Dict((key, mapper[val]) for key, val in self.items())
        
class Path(str):
    @classmethod
    # Create a Path object from an environment variable
    def env(cls, var):
        return Path(os.environ[var])
    def __init__(self, path):
        pass

    @classmethod
    def save_bytes(self, bytes):
        with open(self, 'wb') as f:
            f.write(bytes)



class Namespace(Dict):
    def __init__(self, *args, **kwargs):
        self.var(*args, **kwargs)


    def var(self, *args, **kwargs):
        kvs = Dict()
        
        for arg in args:
            if isinstance(arg, str): # if arg is a string, set it as a key with value True
                kvs[arg] = True
            elif isinstance(arg, dict): # if arg is a dict, update the namespace with its key-value pairs
                kvs.update(arg)
            else:
                raise TypeError("Invalid argument type: {}".format(type(arg)))
        kvs.update(kwargs) # update the namespace with keyword arguments
        self.update(kvs) # update the namespace with the key-value pairs

if __name__ == "__main__":
    print("Hello, World!")