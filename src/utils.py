import subprocess, sys, os, re, tempfile, zipfile, gzip, io, shutil, string, random, itertools, pickle, json, yaml, gc, inspect
from collections import OrderedDict, defaultdict, Counter




#-------------------------Utility functions-----------------------
def recure(obj, func):
    """Recursively apply func to all non-dict, non-list elements in obj."""
    if isinstance(obj, dict): # if obj is a dict, apply func to its values
        return {k: recure(v, func) for k, v in obj.items()}
    elif isinstance(obj, list): # if obj is a list, apply func to its elements
        return [recure(item, func) for item in obj]
    else:
        return func(obj)

def format_yaml(dict_):
    """Convert all Path objects in dict_ to their string representation."""
    dict_ = recure(dict_, lambda x: x._ if isinstance(x, Path) else dict(x) if isinstance(x, Dict) else x)
    return yaml.dump(dict_)

def flatten(obj):
    return [item for sublist in obj for item in sublist]

def shell(cmd, wait = True, stdout = subprocess.PIPE, stderr = subprocess.PIPE):
    """Run a shell command and return the process object."""
    if not isinstance(cmd, str):
        cmd = ' '.join(cmd)
    process = subprocess.Popen(cmd, shell=True, stdout=stdout, stderr=stderr)
    if not wait:
        return process
    out, err = process.communicate()
    return out.decode().rstrip('\n') if out else '', err.decode().rstrip('\n') if err else ''


#-------------------------Utility classes-------------------------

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
    @classmethod
    def env(cls, var):
        return Path(os.environ[var])
    def __init__(self, path):
        pass

    #TO DO    
    @classmethod
    def save_bytes(self, bytes):
        with open(self, 'wb') as f:
            f.write(bytes)

    @property
    def _(self):
        return str(self)
    
    @property
    def _real(self):
        return Path(os.path.realpath(os.path.expanduser(self)))
    @property
    def _up(self):
        path = os.path.dirname(self.rstrip('/'))
        if path == '':
            path = os.path.dirname(self._real.rstrip('/'))
        return Path(path)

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
        return self
    def unvar(self, *args):
        for arg in args:
            self.pop(arg)
        return self
    def setdefaults(self,*args, **kwargs):
        args = [arg for arg in args if arg not in self]
        kwargs = {key: val for key, val in kwargs.items() if key not in self}
        return self.var(*args, **kwargs)
    
    def __getattr__(self, key):
        try:
            return self[key]
        except KeyError:
            raise AttributeError(f"'Namespace' object has no attribute '{key}'")
    def __setattr__(self, key, value):
        self[key] = value
        

