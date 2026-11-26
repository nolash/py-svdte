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


"""Get the schema for the corresponding DTE asset type.

Used for validation during JSON serialization.

:param typ: The asset type.
:type typ: :py:enum:`svdte.dte.DTEValue` of type `svdte.dte.DTECat.DOC`.
:raises KeyError: If no schema is associated with the given type.
:returns: The JSON schema
:rtype: dict

.. todo::
    Should also raise TypeError if DTEValue not passed.

.. seealso::
    :py:class:`svdte.base.Exportable`
"""
def schema_for(typ):
    fp = os.path.join(schema_path, schemafiles[typ])
    f = open(fp, 'r')
    o = json.load(f)
    f.close()
    return o


"""Create an JSON instance according to the properties of the corresponding JSON schema.

The JSON returned will not have any values set for any properties.

The parameter is passed to :func:`schema_for`

:return: Resulting JSON document.
:rtype: str
"""
def template_from(typ):
    o = schema_for(typ)
    return schema_to_template(o)


"""Helper function to generate a JSON template dict from the properties of a schema.

:param schema: The JSON schema, as received from :func:`schema_for`
:type schema: dict
"""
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


"""Convenience function for :func:`schema_to_dict` that allows passing a file path for the schema location.

Raises any exception that may be associated with opening files.

:param schema_file: Path to schema file.
:type schema_file: str
:return: The JSON schema.
:rtype: dict
"""
def schema_file_to_dict(schema_file):
    f = open(schema_file, 'r')
    o = json.load(f)
    f.close()
    return schema_to_dict(o)


"""Wrapper for the JSON string serializer`
"""
def dict_to_values(v):
    return json.dumps(v)


"""Create JSON template for existing schema object.

:param schema: The JSON schema.
:type schema: dict
:return: JSON template
:rtype: str
"""
def schema_to_template(schema):
    o = schema_to_dict(schema)
    return dict_to_values(o)


"""Convenience function for :func:`schema_to_template` that allows for passing a file path for the schema location.

Raises any exception that may be associated with opening files.

:param schema_file: Path to schema file
:type schema_file: str
:return: JSON template
:rtype: str
"""
def schema_file_to_template(schema_file):
    o = schema_file_to_dict(schema_file)
    return dict_to_values(o)
