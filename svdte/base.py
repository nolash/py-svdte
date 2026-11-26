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

    def get_type(self):
        """Abstract method for getting type of DTE asset.

        Value returned depends on the inherited class.

        """
        raise NotImplementedError()


    def serialize(self):
        """Abstract method for serialization of the DTE asset to dict.

        """
        raise NotImplementedError()


    def export(self):
        """Export DTE asset to JSON.

        Validates the serialization against its corresponding JSON schema.

        :return: JSON serialization.
        :rtype: str

        """
        o = self.serialize()
        self.schema_validate(o)
        s = json.dumps(o)
        return s


    
    def schema_validate(self, o):
        """Validate the serialized value against the JSON schema corresponding to the type of the DTE asset inheriting this class.

        :param o: The serialized DTE asset (produced by :meth:`serialize`)
        :type o: dict
        :return: Parameter `o` unchanged.
        :rtype: dict

        """
        typ = self.get_type()
        schema = schema_for(typ)
        logg.debug('validating instance {}'.format(json.dumps(o)))
        schema_validate(instance=o, schema=schema)
        return o
