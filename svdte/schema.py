import json
import os

from jsonschema import validate

from svdte.dte.registry import data_path
from svdte.dte import DTEType


schema_validate = validate

schema_path = os.path.join(data_path, 'schema')
schemafiles = {
    DTEType.CCFE: 'v4/fe-ccf-v4.json',
    DTEType.FE: 'v2/fe-f-v2.json',
    DTEType.FSEE: 'v2/fe-fse-v2.json',
        }
def schema_for(typ):
    fp = os.path.join(schema_path, schemafiles[typ])
    f = open(fp, 'r')
    o = json.load(f)
    f.close()
    return o


def template_from(typ):
    o = schema_for(typ)
    return schema_to_template(o)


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


def schema_to_template(schema):
    o = schema_to_dict(schema)
    return dict_to_values(o)


def schema_file_to_template(schema_file):
    o = schema_file_to_dict(schema_file)
    return dict_to_values(o)
