"""!Handling for the per-emitter, per-sub-entity "Número de Contról" in DTE assets.
"""
import datetime
import re

from svdte.registry import DTEValue, DTECtrl, DTECat, DTEValueReverse
from svdte import tz



STOREKEY = b'\x03'

def ctrl_key_for(doc, est=DTEValue.EST_HEAD, eno=1, pno=1, year=None, env=DTEValue.ENV_TEST):
    """!Create a compressed "Número de Contról, suitable for storage.

    @param doc A `DTEValue` of type `DTECat.DOC` defining the DTE document type for the code.
    @param est A `DTEValue` of type `DTECat.EST` defining the establishment type for the code.
    @param eno The establishment number.
    @param pno The location number.
    @param year The year the Número de Contról is valid for.
    @return The key to be used for storage
    """
    k = bytes([int(env.value[1])])
    if year == None:
        dt = datetime.datetime.now(tz)
        year = dt.year
    k += year.to_bytes(2, byteorder='big')
    v = int(doc.value[1])
    k += v.to_bytes(1, byteorder='big')
    v = int(est.value[1])
    k += v.to_bytes(1, byteorder='big')
    k += eno.to_bytes(2, byteorder='big')
    k += pno.to_bytes(2, byteorder='big')
    return k


def from_ctrl_key(k):
    c = 0
    env = k[c]
    c += 1
    v = k[c:c+2]
    year = int.from_bytes(v, byteorder='big')
    c += 2
    doc = k[c]
    c += 1
    est = k[c]
    c += 1
    v = k[c:c+2]
    eno = int.from_bytes(v, byteorder='big')
    c += 2
    v = k[c:c+2]
    pno = int.from_bytes(v, byteorder='big')
    return (doc, est, eno, pno, year, env,)


def to_ctrl_str(doc, est, eno, pno, serial, year=None):
    """!Create a compressed "Número de Contról, suitable for DTE JSON payload.

    @param doc A `DTEValue` of type `DTECat.DOC` defining the DTE document type for the code.
    @param est A `DTEValue` of type `DTECat.EST` defining the establishment type for the code.
    @param eno The establishment number.
    @param pno The location number.
    @param v The serial number of the year in question, expanded to 15 digits.
    @param year If specified, will be the value of the four most significant digits in the 15-digit serial field.
    @return Completed Número de Contról string.
    """
    est_letter = getattr(DTECtrl, 'EST' + est.value[1]).value
    return 'DTE-{}-{}{:03d}P{:03d}-{:015d}'.format(
            doc.value[1],
            est_letter,
            eno,
            pno,
            serial,
            )


re_ctrl = r'DTE-(\d{2})-(\w)(\d{3})P(\d{3})-(\d{15})$'
def from_ctrl_str(ctrl_str, year=None):
    v = re.match(re_ctrl, ctrl_str)
    if v == None:
        raise ValueError('invalid ctrl string')
    k = DTECat.DOC.name
    k = getattr(DTEValueReverse, k + '_' + v.group(1))
    doc = getattr(DTEValue, k.value)
    k = DTECat.EST.name
    k = getattr(DTEValueReverse, k + '_' + v.group(2))
    est = getattr(DTEValue, k.value)
    eno = int(v.group(3))
    pno = int(v.group(4))
    c = int(v.group(5))
    if year == None:
        dt = datetime.datetime.now(tz)
        year = dt.year
    return (doc, est, eno, pno, c, year,)


class Ctrl:
    """!Store wrapper to keep state of serial numbers of emitted "Números de Contról."

    @param store A connected `svdte.store.Store` instance.
    """
    def __init__(self, store):
        self.store = store


    # make sure a particular ctrl key exists
    def __ensure(self, doc, est=DTEValue.EST_HEAD, eno=1, pno=1, year=None, env=DTEValue.ENV_TEST):
        k = ctrl_key_for(doc, est=est, eno=eno, pno=pno, year=year, env=env)
        k = STOREKEY + k
        b = None
        try:
            b = self.store.get(k)
        except FileNotFoundError:
            pass
        if b == None:
            b = int(0).to_bytes(4, byteorder='big')
            self.store.put(k, b)
        return k


    # get the current serial value for the ctrl key
    def __cur(self, doc, est=DTEValue.EST_HEAD, eno=1, pno=1, year=None, env=DTEValue.ENV_TEST):
        k = self.__ensure(doc, est=est, eno=eno, pno=pno, year=year, env=env)
        b = self.store.get(k)
        return (k, int.from_bytes(b, byteorder='big'),)


    """!Get the next serial value for a ctrl key, without incrementing the state.

    @see `ctrl_key_for` for a description of the parameters.
    @see `Ctrl.next` for return value.
    """
    def get(self, doc, est=DTEValue.EST_HEAD, eno=1, pno=1, year=None, env=DTEValue.ENV_TEST):
        return self.next(doc, est=est, eno=eno, pno=pno, year=year, env=env, commit=False) 


    """!Get the next "Número de Contról" string for a ctrl key, without incrementing the state.

    @see `ctrl_key_for` for a description of the parameters.
    @see `Ctrl.next_str` for return value.
    """
    def get_str(self, doc, est=DTEValue.EST_HEAD, eno=1, pno=1, year=None, env=DTEValue.ENV_TEST):
        return self.next_str(doc, est=est, eno=eno, pno=pno, year=year, env=env, commit=False) 


    """!Get the next serial value for a ctrl key, optionally incrementing the state.

    @param commit if True, state will be incremented.
    @see `ctrl_key_for` for a description of the remaining parameters.
    @return The serial number an integer.
    """
    def next(self, doc, est=DTEValue.EST_HEAD, eno=1, pno=1, year=None, env=DTEValue.ENV_TEST, commit=True):
        k, v = self.__cur(doc, est=est, eno=eno, pno=pno, year=year, env=env)
        v += 1
        if commit:
            b = v.to_bytes(4, byteorder='big')
            self.store.put(k, b, exist_ok=True)
        return v

    
    """!Get the next "Número de Contról" string for a ctrl key, without incrementing the state.
    @param commit if True, state will be incremented.
    @see `ctrl_key_for` for a description of the remaining parameters.
    @return Same value as `to_ctrl_str` with the retrieved serial.
    """
    def next_str(self, doc, est=DTEValue.EST_HEAD, eno=1, pno=1, year=None, env=DTEValue.ENV_TEST, commit=True):
        v = self.next(doc, est=est, eno=eno, pno=pno, year=year, env=env, commit=commit)
        return to_ctrl_str(doc, est, eno, pno, v)
