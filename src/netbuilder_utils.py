def val_to_str(val):
    return str(val).lower() if isinstance(val, bool) else str(val)

def dict_kv_to_str(dict):
    return dict(map(val_to_str, item) for item in dict.items())

def str_to_val(str):
    for val in int, float:
        try:
            return val(str)
        except (ValueError, TypeError):
            pass
    return str

def values_str_to_val(d):
    for key, val in d.items():
        d[key] = str_to_val(val)
    return d