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
    """!Abstract class for classes that enable JSON export.
    """

    def get_type(self):
        """!Abstract method for getting type of DTE asset.

        Value returned depends on the inherited class.
        """
        raise NotImplementedError()


    def serialize(self):
        """!Create a dict object for the implementing object mapped to the of the json-schema of the DTE.

        @return Serialized object as dict
        """
        raise NotImplementedError()


    def validate(self):
        """!Run validation checks for set properties before serialization.

        @return Boolean, whether or not state of class is valid.
        """

    def export(self):
        """!Export DTE asset to JSON.

        Validates the serialization against its corresponding JSON schema.

        @return JSON serialization.
        """
        o = self.serialize()
        self.schema_validate(o)
        s = json.dumps(o)
        return s


    
    def schema_validate(self, o):
        """!Validate the serialized value against the JSON schema corresponding to the type of the DTE asset inheriting this class.

        @param The serialized DTE asset (produced by `serialize`) as dict
        @return Parameter `o` unchanged.
        """
        typ = self.get_type()
        schema = schema_for(typ)
        schema_validate(instance=o, schema=schema)
        return o
