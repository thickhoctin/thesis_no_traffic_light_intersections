import subprocess, sys, os, re, tempfile, zipfile, gzip, io, shutil, string, random, itertools, pickle, json, yaml, gc, inspect
from collections import OrderedDict, defaultdict, Counter
from glob import glob
import numpy as np
import pandas as pd
import torch    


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

def dif(keep, **kwargs):
    '''"""Return a dict of key-value pairs in kwargs that are different from keep."""'''
    return kwargs if keep else {}


def load_json(path):
    with open(path, 'r+') as f:
        return json.load(f)
    
def save_json(path, obj):
    with open(path, 'w+') as f:
        json.dump(obj, f, indent=4, sort_keys=True)
def format_json(dict_):
    return json.dumps(dict_, indent=4, sort_keys=True)
def load_text(path, encoding='utf-8'):
    with open(path, 'r', encoding=encoding) as f:
        return f.read()
def save_text(path, text, encoding='utf-8'):
    with open(path, 'w', encoding=encoding) as f:
        f.write(text)
def load_pickle(path):
    with open(path, 'rb') as f:
        return pickle.load(f)
def save_pickle(path, obj):
    with open(path, 'wb') as f:
        pickle.dump(obj, f)

def lmap(fn, *iterables):
    '''Like map but returns a list.'''
    return [fn(*xs) for xs in zip(*iterables)]

def extract(input_path, output_path=None):
    '''Extracts a zip or gzip file to the specified output path.'''
    if input_path[-3:] == '.gz':
        if not output_path:
            output_path = input_path[:-3]
        with gzip.open(input_path, 'rb') as f_in:
            with open(output_path, 'wb') as f_out:
                f_out.write(f_in.read())
    else:
        raise RuntimeError('Don\'t know file extension for ' + input_path)

def recurse(x, fn):
    '''
    Description: Recursively applies a function to all elements in a nested structure.
    @param x: Input (dict, list, tuple, or value).
    @param fn: Function to apply.
    @return: Structure with function applied to all leaves.
    '''
    if isinstance(x, dict):
        return type(x)((k, recurse(v, fn)) for k, v in x.items())
    elif isinstance(x, (list, tuple)):
        return type(x)(recurse(v, fn) for v in x)
    return fn(x)

def wget(link, output_dir):
    '''Downloads a file from a URL to the specified output directory using wget.'''
    cmd = 'wget %s -P %s' % (link, output_dir)
    shell(cmd)
    output_path = Path(output_dir) / os.path.basename(link)
    if not output_path.exists(): raise RuntimeError('Failed to run %s' % cmd)
    return output_path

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
    """"""
    @classmethod
    def env(cls, var):
        return Path(os.environ[var])

    def __init__(self, path):
        pass

    def __add__(self, subpath):
        return Path(str(self) + str(subpath))

    def __truediv__(self, subpath):
        return Path(os.path.join(str(self), str(subpath)))

    def __floordiv__(self, subpath):
        return (self / subpath)._

    def ls(self, show_hidden=True, dir_only=False, file_only=False):
        subpaths = [Path(self / subpath) for subpath in os.listdir(self) if show_hidden or not subpath.startswith('.')]
        isdirs = [os.path.isdir(subpath) for subpath in subpaths]
        subdirs = [subpath for subpath, isdir in zip(subpaths, isdirs) if isdir]
        files = [subpath for subpath, isdir in zip(subpaths, isdirs) if not isdir]
        if dir_only:
            return subdirs
        if file_only:
            return files
        return subdirs, files

    def lsdirs(self, show_hidden=True):
        return self.ls(show_hidden=show_hidden, dir_only=True)

    def lsfiles(self, show_hidden=True):
        return self.ls(show_hidden=show_hidden, file_only=True)

    def lslinks(self, show_hidden=True, exist=None):
        '''
        Description: Lists symbolic links in the directory, optionally filtering by existence.
        @param show_hidden: Whether to include hidden files/dirs.
        @param exist: If set, filter by whether the link exists.
        @return: List of Path objects that are symlinks.
        '''
        dirs, files = self.ls(show_hidden=show_hidden)
        return [x for x in dirs + files if x.islink() and (
            exist is None or not (exist ^ x.exists()))]

    def glob(self, glob_str):
        '''
        Description: Returns a list of Paths matching a glob pattern.
        @param glob_str: Glob pattern string.
        @return: List of Path objects.
        '''
        return [Path(p) for p in glob(self / glob_str, recursive=True)]

    def re(self, re_pattern):
        '''
        Description: Returns a list of Paths matching a regex pattern (directory tree).
        @param re_pattern: Regex pattern string (split by '/').
        @return: List of Path objects.
        '''
        subpatterns = lmap(re.compile, re_pattern.split('/'))
        matches = []
        dirs, files = self.ls()
        for pattern in subpatterns[:-1]:
            new_dirs, new_files = [], []
            for d in filter(lambda x: pattern.fullmatch(x._name), dirs):
                d_dirs, d_files = d.ls()
                new_dirs.extend(d_dirs)
                new_files.extend(d_files)
            dirs, files = new_dirs, new_files
        return sorted(filter(lambda x: subpatterns[-1].fullmatch(x._name), dirs + files))

    def recurse(self, dir_fn=None, file_fn=None):
        '''
        Description: Recursively applies functions to all subdirs and files in directory.
        @param dir_fn: Function to apply to directories.
        @param file_fn: Function to apply to files.
        @return: None
        '''
        if dir_fn is not None:
            dir_fn(self)
        dirs, files = self.ls()
        if file_fn is not None:
            list(map(file_fn, files))
        for dir in dirs:
            dir.recurse(dir_fn=dir_fn, file_fn=file_fn)

    def mk(self):
        '''
        Description: Creates the directory (including parents).
        @return: Self (Path object).
        '''
        os.makedirs(self, exist_ok=True)
        return self

    def dir_mk(self):
        '''
        Description: Creates the parent directory of this path.
        @return: Self (Path object).
        '''
        self._up.mk()
        return self

    def rm(self):
        '''
        Description: Removes the file or directory at this path.
        @return: Self (Path object).
        '''
        if self.isfile() or self.islink():
            os.remove(self)
        elif self.isdir():
            shutil.rmtree(self)
        return self

    def unlink(self):
        '''
        Description: Removes a symbolic link.
        @return: Self (Path object).
        '''
        os.unlink(self)
        return self


    def mv(self, dest):
        '''
        Description: Moves this file or directory to a new destination.
        @param dest: Destination path.
        @return: None
        '''
        shutil.move(self, dest)

    def mv_from(self, src):
        '''
        Description: Moves a file or directory from src to this path.
        @param src: Source path.
        @return: None
        '''
        shutil.move(src, self)

    def cp(self, dest):
        '''
        Description: Copies this file to a new destination.
        @param dest: Destination path.
        @return: None
        '''
        shutil.copy(self, dest)

    def cp_from(self, src):
        '''
        Description: Copies a file from src to this path.
        @param src: Source path.
        @return: None
        '''
        shutil.copy(src, self)

    def link(self, target, force=False):
        '''
        Description: Creates a symbolic link at this path to the target.
        @param target: Target path.
        @param force: If True, overwrite existing link.
        @return: None
        '''
        if self.lexists():
            if not force:
                return
            else:
                self.rm()
        os.symlink(target, self)

    def exists(self):
        '''
        Description: Checks if the path exists.
        @return: True if exists, else False.
        '''
        return os.path.exists(self)

    def lexists(self):
        '''
        Description: Checks if the path exists (including broken symlinks).
        @return: True if exists, else False.
        '''
        return os.path.lexists(self)

    def isfile(self):
        '''
        Description: Checks if the path is a file.
        @return: True if file, else False.
        '''
        return os.path.isfile(self)

    def isdir(self):
        '''
        Description: Checks if the path is a directory.
        @return: True if directory, else False.
        '''
        return os.path.isdir(self)

    def islink(self):
        '''
        Description: Checks if the path is a symbolic link.
        @return: True if symlink, else False.
        '''
        return os.path.islink(self)

    def chdir(self):
        '''
        Description: Changes the current working directory to this path.
        @return: None
        '''
        os.chdir(self)

    def rel(self, start=None):
        '''
        Description: Returns the relative path from start to this path.
        @param start: Start path (optional).
        @return: Path object (relative path).
        '''
        return Path(os.path.relpath(self, start=start))

    def clone(self):
        '''
        Description: Returns a new Path with an incremented suffix if the path exists.
        @return: New Path object.
        '''
        name = self._name
        match = re.search('__([0-9]+)$', name)
        if match is None:
            base = self + '__'
            i = 1
        else:
            initial = match.group(1)
            base = self[:-len(initial)]
            i = int(initial) + 1
        while True:
            path = Path(base + str(i))
            if not path.exists():
                return path
            i += 1

    @property
    def _(self):
        '''
        Description: Returns the string representation of the path.
        @return: String path.
        '''
        return str(self)

    @property
    def _real(self):
        '''
        Description: Returns the absolute, expanded path.
        @return: Path object (absolute path).
        '''
        return Path(os.path.realpath(os.path.expanduser(self)))

    @property
    def _up(self):
        '''
        Description: Returns the parent directory as a Path.
        @return: Path object (parent directory).
        '''
        path = os.path.dirname(self.rstrip('/'))
        if path == '':
            path = os.path.dirname(self._real.rstrip('/'))
        return Path(path)

    @property
    def _name(self):
        '''
        Description: Returns the base name of the path.
        @return: Path object (base name).
        '''
        return Path(os.path.basename(self))

    @property
    def _stem(self):
        '''
        Description: Returns the stem (filename without extension).
        @return: Path object (stem).
        '''
        return Path(os.path.splitext(self)[0])

    @property
    def _basestem(self):
        '''
        Description: Returns the base stem (recursively removes extensions).
        @return: Path object (base stem).
        '''
        new = self._stem
        while new != self:
            new, self = new._stem, new
        return new

    @property
    def _ext(self):
        '''
        Description: Returns the file extension.
        @return: Path object (extension).
        '''
        return Path(os.path.splitext(self)[1])

    extract = extract
    load_json = load_json
    save_json = save_json
    load_txt = load_sh = load_text
    save_txt = save_sh = save_text
    load_p = load_pickle
    save_p = save_pickle

    def save_bytes(self, bytes):
        '''
        Description: Saves bytes to this file.
        @param bytes: Bytes to write.
        @return: None
        '''
        with open(self, 'wb') as f:
            f.write(bytes)

    def load_csv(self, index_col=0, **kwargs):
        '''
        Description: Loads a CSV file into a pandas DataFrame.
        @param index_col: Index column for DataFrame.
        @param **kwargs: Additional pandas read_csv arguments.
        @return: pandas DataFrame.
        '''
        return pd.read_csv(self, index_col=index_col, **kwargs)

    def save_csv(self, df, float_format='%.5g', **kwargs):
        '''
        Description: Saves a pandas DataFrame to a CSV file.
        @param df: DataFrame to save.
        @param float_format: Float format string.
        @param **kwargs: Additional pandas to_csv arguments.
        @return: None
        '''
        df.to_csv(self, float_format=float_format, **kwargs)

    def load_npy(self):
        '''
        Description: Loads a numpy array from a .npy file.
        @return: numpy array.
        '''
        return np.load(self, allow_pickle=True)

    def save_npy(self, obj):
        '''
        Description: Saves a numpy array to a .npy file.
        @param obj: numpy array to save.
        @return: None
        '''
        np.save(self, obj)

    def load_yaml(self):
        '''
        Description: Loads a YAML file and returns the parsed object.
        @return: Parsed YAML object.
        '''
        with open(self, 'r') as f:
            return yaml.safe_load(f)

    def save_yaml(self, obj):
        '''
        Description: Saves an object as YAML to this file.
        @param obj: Object to save.
        @return: None
        '''
        obj = recurse(obj, lambda x: x._ if isinstance(x, Path) else dict(x) if isinstance(x, Dict) else x)
        with open(self, 'w') as f:
            yaml.dump(obj, f, default_flow_style=False, allow_unicode=True)

    def load_pth(self):
        '''
        Description: Loads a PyTorch model from a .pth file.
        @return: Loaded PyTorch object.
        '''
        return torch.load(self)

    def save_pth(self, obj):
        '''
        Description: Saves a PyTorch object to a .pth file.
        @param obj: PyTorch object to save.
        @return: None
        '''
        torch.save(obj, self)

    def load_pdf(self):
        '''
        Description: Loads a PDF file and returns a PdfReader object.
        @return: PdfReader object.
        Can use index and slice obj.pages for the pages, then call Path.save_pdf to save
        '''
        from pdfrw import PdfReader
        return PdfReader(self)

    def save_pdf(self, pages):
        '''
        Description: Saves PDF pages to this file.
        @param pages: PDF pages to save.
        @return: None
        '''
        from pdfrw import PdfWriter
        writer = PdfWriter()
        writer.addpages(pages)
        writer.write(self)

    def load(self):
        '''
        Description: Loads an object from this file, inferring the format from the extension.
        @return: Loaded object.
        '''
        return eval('self.load_%s' % self._ext[1:])()

    def save(self, obj):
        '''
        Description: Saves an object to this file, inferring the format from the extension.
        @param obj: Object to save.
        @return: None
        '''
        return eval('self.save_%s' % self._ext[1:])(obj)

    def replace_txt(self, replacements, dst=None):
        '''
        Description: Replaces text in the file according to a replacements dict and saves.
        @param replacements: Dict of {old: new} replacements.
        @param dst: Destination path (optional).
        @return: None
        '''
        content = self.load_txt()
        for k, v in replacements.items():
            content = content.replace(k, v)
        (dst or self).save_txt(content)

    def update_dict(self, updates={}, vars=[], unvars=[], dst=None):
        '''
        Description: Updates a dict stored in this file, optionally setting/unsetting keys, and saves.
        @param updates: Dict of updates.
        @param vars: List of keys to set True.
        @param unvars: List of keys to remove.
        @param dst: Destination path (optional).
        @return: None
        '''
        d = self.load()
        for k in vars:
            d[k] = True
        for k in unvars:
            d.pop(k, None)
        d.update(updates)
        (dst or self).save(d)

    def torch_strip(self, dst):
        '''
        Description: Removes 'opt' and 'step' keys from a torch checkpoint dict and saves.
        @param dst: Destination path.
        @return: None
        '''
        self.update_dict(unvars=['opt', 'step'], dst=dst)

    def wget(self, link):
        '''
        Description: Downloads a file to this directory using wget.
        @param link: URL to download.
        @return: Path to downloaded file.
        '''
        if self.isdir():
            return Path(wget(link, self))
        raise ValueError('Path %s needs to be a directory' % self)

    def replace(self, old, new=''):
        '''
        Description: Returns a new Path with replaced substring.
        @param old: Substring to replace.
        @param new: Replacement string.
        @return: New Path object.
        '''
        return Path(super().replace(old, new))

    def search(self, pattern):
        '''
        Description: Searches for a regex pattern in the path string.
        @param pattern: Regex pattern.
        @return: Match object or None.
        '''
        return re.search(pattern, self)

    def search_pattern(self, pattern):
        '''
        Description: Returns the first matching group for a regex pattern in the path string.
        @param pattern: Regex pattern.
        @return: String of the first match.
        '''
        return self.search(pattern).group()

    def search_groups(self, pattern):
        '''
        Description: Returns all matching groups for a regex pattern in the path string.
        @param pattern: Regex pattern.
        @return: Tuple of matching groups.
        '''
        return self.search(pattern).groups()

    def search_group(self, pattern):
        '''
        Description: Returns the first group for a regex pattern in the path string.
        @param pattern: Regex pattern.
        @return: String of the first group.
        '''
        return self.search_groups(pattern)[0]

    def findall(self, pattern):
        '''
        Description: Finds all non-overlapping matches of a regex pattern in the path string.
        @param pattern: Regex pattern.
        @return: List of matches.
        '''
        return re.findall(pattern, self)

        

class Namespace(Dict):
    def __init__(self, *args, **kwargs):
        '''
        Description: Initializes the Namespace with given variables.
        @param *args: Positional arguments (str or dict).
        @param **kwargs: Keyword arguments.
        @return: None
        '''
        self.var(*args, **kwargs)

    def var(self, *args, **kwargs):
        '''
        Description: Sets variables in the Namespace from args and kwargs.
        @param *args: Strings (set True) or dicts (update).
        @param **kwargs: Key-value pairs to set.
        @return: Self (Namespace).
        '''
        kvs = Dict()
        for a in args:
            if isinstance(a, str):
                kvs[a] = True
            else: # a is a dictionary
                kvs.update(a)
        kvs.update(kwargs)
        self.update(kvs)
        return self

    def unvar(self, *args):
        '''
        Description: Removes variables from the Namespace.
        @param *args: Keys to remove.
        @return: Self (Namespace).
        '''
        for a in args:
            self.pop(a)
        return self

    def setdefaults(self, *args, **kwargs):
        '''
        Description: Sets default values for keys not already in the Namespace.
        @param *args: Keys to set True if not present.
        @param **kwargs: Key-value pairs to set if not present.
        @return: Self (Namespace).
        '''
        args = [a for a in args if a not in self]
        kwargs = {k: v for k, v in kwargs.items() if k not in self}
        return self.var(*args, **kwargs)

    def __getattr__(self, key):
        try:
            return self[key]
        except KeyError as e:
            self.__getattribute__(key)

    def __setattr__(self, key, value):
        self[key] = value