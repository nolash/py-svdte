import json


def schema_to_dict(schema):
    r = {}
    for k, v in schema.get("properties", {}).items():
        t = v["type"]
        if t == "string":
            r[k] = v.get("default", "")
        elif t == "integer":
            r[k] = v.get("default", 0)
        elif t == "number":
            r[k] = v.get("default", 0.0)
        elif t == "boolean":
            r[k] = v.get("default", False)
        elif t == "array":
            r[k] = [schema_to_dict(v["items"])] if "items" in v else []
        elif t == "object":
            r[k] = schema_to_dict(v)
    return r


def schema_file_to_dict(schema_file):
    f = open(schema_file, 'r')
    o = json.load(f)
    f.close()
    return schema_to_dict(o)


def dict_to_values(v):
    return json.dumps(v)
