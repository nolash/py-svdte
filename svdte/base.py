import os
import logging
import json
from json import encoder

from jsonschema import validate

from svdte.dte.registry import data_path
from svdte.dte import DTEType

logg = logging.getLogger('base')

encoder.FLOAT_REPR = lambda o: format(o, '.2f')

schema_path = os.path.join(data_path, 'schema')
schemafiles = {
    DTEType.CCFE: 'v4/fe-ccf-v4.json',
        }
def schema_for(typ):
    fp = os.path.join(schema_path, schemafiles[typ])
    f = open(fp, 'r')
    o = json.load(f)
    f.close()
    return o


class Exportable:

    def get_type(self):
        raise NotImplementedError()


    def serialize(self):
        raise NotImplementedError()


    def export(self):
        o = self.serialize()
        logg.debug('validating {}'.format(o))
        self.__schema_validate(o)
        s = json.dumps(o)


    def __schema_validate(self, o):
        typ = self.get_type()
        schema = schema_for(typ)
        validate(instance=o, schema=schema)
        return o
