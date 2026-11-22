import json
import os
import enum

from .registry import logg, fieldcount, fields, fieldinfo

class DTE:
    
    def __init__(self, typ):
        k = typ.value
        logg.debug('New document ' + k)
        self.typ = typ
        self.v = []
        for i in range(fieldcount):
            self.v.append(None)
        self.k = fields[typ.name]


    def validate(self, v, replace=False):
        k = int(v.value[0])
        if k not in self.k:
            raise ValueError('invalid field {} for document type, have {}'.format(k, self.k))
        if not replace:
            if self.v[k] != None:
                raise PermissionError('value exists')
        return v


    def set(self, o, replace=False):
        o = self.validate(o, replace=replace)
        k = o.value[0]
        v = o.value[1]
        self.v[k] = v


    def export(self):
        pass


    def __str__(self):
        s = ''
        for k in self.k:
            s += "CAT-{:03d} {}: {}\n".format(k, fieldinfo[k], self.v[k])
        return s
