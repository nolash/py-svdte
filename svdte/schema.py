"""!Functions and resources relating to JSON validation.
"""
import json
import os
import logging
import enum

import fastjsonschema

from svdte.registry import data_path, DTEValue, DTEValueReverse, DTECat

logg = logging.getLogger('schema')

schema_path = os.path.join(data_path, 'schema')
legacy_path = os.path.join(schema_path, 'legacy')
schemafiles = {
    DTEValue.DOC_CCFE: 'v4/fe-ccf-v4.json',
    DTEValue.DOC_FE: 'v2/fe-f-v2.json',
    DTEValue.DOC_FSEE: 'v2/fe-fse-v2.json',
    DTEValue.DOC_CDE: 'v2/fe-cd-v2.json',
        }
legacyprefix = {
    DTEValue.DOC_CCFE: 'DTE-CCFE',
    DTEValue.DOC_FE: 'DTE-FE',
    DTEValue.DOC_FSEE: 'DTE-FSEE',
    DTEValue.DOC_CDE: 'DTE-CDE',
        }


class ValidationType(enum.IntEnum):
    LATEST = 0
    LEGACY = 1
    PASS = 8


# TODO: it doesnt feel clean to directly inspect the instance here, we should rather already know the type somehow
def schema_validate_legacy(instance, typ=ValidationType.LEGACY):
    s = getattr(DTEValueReverse, DTECat.DOC.name + '_' + instance['identificacion']['tipoDte'])
    k = getattr(DTEValue, s.value)
    k = legacyprefix[k]
    l = len(k)
    r = False
    for v in os.listdir(legacy_path):
        if v[:l] == k:
            fp = os.path.join(legacy_path, v)
            f = open(fp, 'r')
            o = json.load(f)
            try:
                schema_validate(instance, o, typ=None)
                logg.info('legacy schema {} validates'.format(v))
                r = True
            except Exception as e:
                logg.debug('fail validate against schema {} ({}): {}'.format(v, e, instance))
                continue
            break
    if not r:
        if typ == ValidationType.PASS:
            logg.debug('schema validation passthrough reached')
            return (instance, ValidationType.PASS,)
        raise ValueError('no suitable legacy schema found')
    return (instance, ValidationType.LEGACY,)


def schema_validate(instance, schema, typ=ValidationType.LATEST):
    logg.debug('validating {}'.format(instance))
    o = fastjsonschema.compile(schema)
    try:
        o(instance)
        return (instance, ValidationType.LATEST,)
    except fastjsonschema.exceptions.JsonSchemaValueException as e:
        logg.debug('schema fail: {}'.format(e))
    if typ in [ValidationType.LEGACY, ValidationType.PASS]:
        return schema_validate_legacy(instance, typ=typ)
    raise ValueError('invalid JSON')


def schema_for(typ):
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
    schemafile = schemafiles[typ]
    logg.debug('retrieving schema {}'.format(schemafile))
    fp = os.path.join(schema_path, schemafile)
    f = open(fp, 'r')
    o = json.load(f)
    f.close()
    return o


def template_from(typ, minimize=True):
    """Create an JSON instance according to the properties of the corresponding JSON schema.

    The JSON returned will not have any values set for any properties.

    The parameter is passed to :func:`schema_for`

    :return: Resulting JSON document.
    :rtype: str

    """
    o = schema_for(typ)
    return schema_to_template(o, minimize=minimize)


def schema_to_dict(schema, minimize=True):
    """Helper function to generate a JSON template dict from the properties of a schema.

    :param schema: The JSON schema, as received from :func:`schema_for`
    :type schema: dict

    """
    r = {}
    for k, v in schema.get("properties", {}).items():
        t = v["type"]
        if isinstance(t, list):
            havenull = False
            for s in t:
                if s == 'null':
                    havenull = True
            if havenull:
                if minimize:
                    t = None
                else:
                    t = t[0]
            else:
                t = t[0]
        if t == "string":
            r[k] = v.get("default", "")
        elif t == "integer":
            r[k] = v.get("default", 0)
        elif t == "number":
            r[k] = v.get("default", 0.0)
        elif t == "boolean":
            r[k] = v.get("default", False)
        elif t == "array":
            r[k] = [schema_to_dict(v["items"], minimize=minimize)] if "items" in v else []
        elif t == "object":
            r[k] = schema_to_dict(v, minimize=minimize)
    return r


def schema_file_to_dict(schema_file):
    """Convenience function for :func:`schema_to_dict` that allows passing a file path for the schema location.

    Raises any exception that may be associated with opening files.

    :param schema_file: Path to schema file.
    :type schema_file: str
    :return: The JSON schema.
    :rtype: dict

    """
    f = open(schema_file, 'r')
    o = json.load(f)
    f.close()
    return schema_to_dict(o)


def dict_to_values(v):
    """Wrapper for the JSON string serializer`

    """
    return json.dumps(v)


def schema_to_template(schema, minimize=True):
    """Create JSON template for existing schema object.

    :param schema: The JSON schema.
    :type schema: dict
    :return: JSON template
    :rtype: str

    """
    o = schema_to_dict(schema, minimize=minimize)
    return dict_to_values(o)


def schema_file_to_template(schema_file):
    """Convenience function for :func:`schema_to_template` that allows for passing a file path for the schema location.

    Raises any exception that may be associated with opening files.

    :param schema_file: Path to schema file
    :type schema_file: str
    :return: JSON template
    :rtype: str

    """
    o = schema_file_to_dict(schema_file)
    return dict_to_values(o)
