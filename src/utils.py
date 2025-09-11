import subprocess, sys, os, re, tempfile, zipfile, gzip, io, shutil, string, random, itertools, pickle, json, yaml, gc, inspect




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