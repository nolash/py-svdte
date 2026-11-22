import json
from json import encoder

encoder.FLOAT_REPR = lambda o: format(o, '.2f')


class Exportable:

    def serialize(self):
        raise NotImplementedError()


    def export(self):
        o = self.serialize()
        return json.dumps(o)
