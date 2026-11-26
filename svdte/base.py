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
    """Abstract class for classes that enable JSON export.
    """

    """Abstract method for getting type of DTE asset.

    Value returned depends on the inherited class.
    """
    def get_type(self):
        raise NotImplementedError()


    """Abstract method for serialization of the DTE asset to dict.
    """
    def serialize(self):
        raise NotImplementedError()


    """Export DTE asset to JSON.

    Validates the serialization against its corresponding JSON schema.

    :return: JSON serialization.
    :rtype: str
    """
    def export(self):
        o = self.serialize()
        self.schema_validate(o)
        s = json.dumps(o)
        return s


    """Validate the serialized value against the JSON schema corresponding to the type of the DTE asset inheriting this class.

    :param o: The serialized DTE asset (produced by :meth:`serialize`)
    :type o: dict
    :return: Parameter `o` unchanged.
    :rtype: dict
    """
    def schema_validate(self, o):
        typ = self.get_type()
        schema = schema_for(typ)
        schema_validate(instance=o, schema=schema)
        return o
