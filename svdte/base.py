import os
import json
import logging
from json import encoder

from .schema import schema_for, schema_validate

logg = logging.getLogger('base')

encoder.FLOAT_REPR = lambda o: format(o, '.2f')

script_path = os.path.realpath(os.path.dirname(__file__))
data_path = os.path.join(script_path, 'data')

class Exportable:

    def get_type(self):
        raise NotImplementedError()


    def serialize(self):
        raise NotImplementedError()


    def export(self):
        o = self.serialize()
        self.__schema_validate(o)
        s = json.dumps(o)
        return s


    def __schema_validate(self, o):
        typ = self.get_type()
        schema = schema_for(typ)
        schema_validate(instance=o, schema=schema)
        return o
