"""!Base classes for validation and serializations.
"""
import os
import json
import logging
from json import encoder
from decimal import Decimal

from .schema import schema_for, schema_validate, ValidationType
from .registry import DTETypeReverse, DTEValue

logg = logging.getLogger('base')

encoder.FLOAT_REPR = lambda o: format(o, '.2f')

script_path = os.path.realpath(os.path.dirname(__file__))
data_path = os.path.join(script_path, 'data')



class ValidBase:
    """!Schema and values validation base class.
    """

    def validate(self, o, validation_type=False):
        """!Validate the serialized value against the JSON schema corresponding to the type of the DTE asset inheriting this class.

        @param The serialized DTE asset (produced by `serialize`) as dict
        @return Parameter `o` unchanged.
        """
        typ = self.get_type()
        schema = schema_for(typ)
        #schema_validate(instance=o, schema=schema)
        r = schema_validate(o, schema, typ=ValidationType.LATEST)
        return (o, r,)


class Exportable(ValidBase):
    """!Abstract class for classes that enable JSON export.
    """

    def get_uu(self):
        raise NotImplementedError()


    def get_uu_bytes(self):
        raise NotImplementedError()


    def get_type(self):
        """!Abstract method for getting type of DTE asset.

        @return Value returned depends on the inherited class.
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


    def validate_set(self):
        """!Run validation checks for set properties before serialization.

        @return Boolean, whether or not state of class is valid.
        """
        pass


    def export(self, postprocess=None):
        """!Export DTE asset to JSON.

        Validates the serialization against its corresponding JSON schema.

        @return JSON serialization.
        """
        o = self.serialize()
        r = self.validate(o)
        if postprocess != None:
            o = postprocess(o)
        s = json.dumps(o)
        return s

    def export_io(self, w):
        """!Export DTE asset to JSON and write to the provided io.write implementer.

        Validates the serialization against its corresponding JSON schema.

        @return The uu string (e.g. *Código Generación*) for the DTE asset
        """
        o = self.serialize()
        self.validate(o)
        json.dump(o, w)
        return self.get_uu()


    def export_dir(self, d):
        """!Export DTE asset to JSON and write to a file under the given directory path.

        The directory must exist.

        Validates the serialization against its corresponding JSON schema.

        @return The uu string (e.g. *Código Generación*) for the DTE asset.
        """
        o = self.serialize()
        self.validate(o)
        uu = self.get_uu()
        fp = os.path.join(d, uu + '.json')
        f = open(fp, 'w')
        json.dump(o, f)
        f.close()
        return uu


class Importable(ValidBase):
    """!JSON imports base class.
    """

    # TODO: this may belong in the DTE class, since we are inspecting fields directly
    @classmethod
    def __process_import(clas, o, validation_type=ValidationType.LATEST, src=None):
        v = getattr(DTETypeReverse, (o['identificacion']['tipoDte']))
        typ = getattr(DTEValue, v.value)
        sign = o.get('firmaElectronica')
        seal = o.get('selloRecibido')
        if sign:
            del(o['firmaElectronica'])
        if seal:
            del(o['selloRecibido'])

        schema = schema_for(typ)
        r = schema_validate(instance=o, schema=schema, typ=validation_type)

        if sign:
            o['firmaElectronica'] = sign
        if seal:
            o['selloRecibido'] = seal

        return clas.deserialize(o, r[1], src=src)


    @classmethod
    def imprt(clas, s, validation_type=ValidationType.LATEST):
        """!Base class method to instantiate object from JSON string data. 

        @param s JSON string.
        @param validation_type Which schemas to allow for DTE JSON dict validation.
        @return Depends on implementing class.
        """
        o = json.loads(s)
        return clas.__process_import(o, validation_type=validation_type, src=s)
        

    @classmethod
    def imprt_io(clas, w, validation_type=ValidationType.LATEST):
        """!Base class method to instantiate object from `io.Reader`.

        @param w `io.Reader` to read data from.
        @param validation_type Which schemas to allow for DTE JSON dict validation.
        @return Depends on implementing class.
        """
        o = json.load(w)
        return clas.__process_import(o, validation_type=validation_type, src=json.dumps(o))
        

    @classmethod
    def imprt_file(clas, filename, validation_type=ValidationType.LATEST):
        """!Base class method to instantiate object from JSON file.

        @param filename Filename of JSON file.
        @param validation_type Which schemas to allow for DTE JSON dict validation.
        @return Depends on implementing class.
        """
        f = open(filename, 'r')
        o = json.load(f)
        f.close()
        return clas.__process_import(o, validation_type=validation_type, src=json.dumps(o))


    @staticmethod
    def fingerprint(data):
        """!Determine whether the provided data is a DTE asset.

        @return None of not, "Código de Generación" if yes.
        """
        try:
            if isinstance(data, bytes):
                try:
                    data = data.decode('utf-8-sig')
                except UnicodeDecodeError:
                    data = data.decode('latin-1')
        except Exception:
            return None
        o = json.loads(data)
        v = o.get('identificacion')
        if v == None:
            return None
        return v.get('codigoGeneracion')
