import os
import json
import logging
from json import encoder
from decimal import Decimal

from .schema import schema_for, schema_validate
from .registry import DTETypeReverse, DTEValue

logg = logging.getLogger('base')

encoder.FLOAT_REPR = lambda o: format(o, '.2f')

script_path = os.path.realpath(os.path.dirname(__file__))
data_path = os.path.join(script_path, 'data')


class Exportable:
    """!Abstract class for classes that enable JSON export.
    """

    def get_uu(self):
        raise NotImplementedError()


    def get_uu_bytes(self):
        raise NotImplementedError()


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


    def deserialize(self):
        """!Create a dict object for the implementing object mapped to the of the json-schema of the DTE.

        @return Serialized object as dict
        """
        raise NotImplementedError()


    def validate(self):
        """!Run validation checks for set properties before serialization.

        @return Boolean, whether or not state of class is valid.
        """

    def export(self, postprocess=None):
        """!Export DTE asset to JSON.

        Validates the serialization against its corresponding JSON schema.

        @return JSON serialization.
        """
        o = self.serialize()
        self.schema_validate(o)
        if postprocess != None:
            o = postprocess(o)
        s = json.dumps(o)
        return s


    @classmethod
    def __process_import(clas, o):
        v = getattr(DTETypeReverse, (o['identificacion']['tipoDte']))
        typ = getattr(DTEValue, v.value)
        sign = o.get('firmaElectronica')
        seal = o.get('selloRecibido')
        if sign:
            del(o['firmaElectronica'])
        if seal:
            del(o['selloRecibido'])

        schema = schema_for(typ)
        schema_validate(instance=o, schema=schema)

        if sign:
            o['firmaElectronica'] = sign
        if seal:
            o['selloRecibido'] = seal

        return clas.deserialize(o)


    @classmethod
    def imprt(clas, s):
        o = json.loads(s)
        return clas.__process_import(o)
        

    @classmethod
    def imprt_io(clas, w):
        o = json.load(w)
        return clas.__process_import(o)
        

    @classmethod
    def imprt_file(clas, filename):
        f = open(filename, 'r')
        o = json.load(f)
        f.close()
        return clas.__process_import(o)


    def export_io(self, w):
        """!Export DTE asset to JSON and write to the provided io.write implementer.

        Validates the serialization against its corresponding JSON schema.

        @return The uu string (e.g. *Código Generación*) for the DTE asset
        """
        o = self.serialize()
        self.schema_validate(o)
        json.dump(o, w)
        return self.get_uu()


    def export_dir(self, d):
        """!Export DTE asset to JSON and write to a file under the given directory path.

        The directory must exist.

        Validates the serialization against its corresponding JSON schema.

        @return The uu string (e.g. *Código Generación*) for the DTE asset.
        """
        o = self.serialize()
        self.schema_validate(o)
        uu = self.get_uu()
        fp = os.path.join(d, uu + '.json')
        f = open(fp, 'w')
        json.dump(o, f)
        f.close()
        return uu

    
    def schema_validate(self, o):
        """!Validate the serialized value against the JSON schema corresponding to the type of the DTE asset inheriting this class.

        @param The serialized DTE asset (produced by `serialize`) as dict
        @return Parameter `o` unchanged.
        """
        typ = self.get_type()
        schema = schema_for(typ)
        #schema_validate(instance=o, schema=schema)
        schema_validate(o, schema)
        return o
