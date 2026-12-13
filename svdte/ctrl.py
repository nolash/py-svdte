import datetime

from svdte.store import StoreKey
from svdte.registry import DTEValue, DTECtrl
from svdte import tz


def ctrl_key_for(doc, est=DTEValue.EST_HEAD, eno=1, pno=1, year=None):
    k = StoreKey.CTRL.value
    if year == None:
        dt = datetime.datetime.now(tz)
        year = dt.year
    k += year.to_bytes(2, byteorder='big')
    v = int(doc.value[1])
    k = v.to_bytes(2, byteorder='big')
    v = int(est.value[1])
    k += v.to_bytes(2, byteorder='big')
    return k


class Ctrl:

    def __init__(self, store):
        self.store = store


    def __ensure(self, doc, est=DTEValue.EST_HEAD, eno=1, pno=1):
        k = ctrl_key_for(doc, est=est, eno=eno, pno=pno)
        b = None
        try:
            b = self.store.get(k)
        except FileNotFoundError:
            pass
        if b == None:
            b = int(1).to_bytes(4, byteorder='big')
            self.store.put(k, b)
        return k


    def __cur(self, doc, est=DTEValue.EST_HEAD, eno=1, pno=1):
        k = self.__ensure(doc, est=est, eno=eno, pno=pno)
        b = self.store.get(k)
        return (k, int.from_bytes(b, byteorder='big'),)


    def next(self, doc, est=DTEValue.EST_HEAD, eno=1, pno=1):
        k, v = self.__cur(doc, est=est, eno=eno, pno=pno)
        r = v
        v += 1
        b = v.to_bytes(4, byteorder='big')
        self.store.put(k, b, exist_ok=True)
        return r

    
    def next_str(self, doc, est=DTEValue.EST_HEAD, eno=1, pno=1):
        v = self.next(doc, est=est, eno=eno, pno=pno)
        est_letter = getattr(DTECtrl, 'EST' + est.value[1]).value
        return 'DTE-{}-{}{:03d}-P{:03d}-{:015d}'.format(
                doc.value[1],
                est_letter,
                eno,
                pno,
                v,
                )
