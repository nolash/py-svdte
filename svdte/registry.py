"""!Registry of predefined values from the official DTE specifications.

@todo find a better way of documenting (and perhaps instantiating) the DTE* enums, so that they also appear in namespace documentation.
"""
import os
import logging
import enum
import csv

from pycountry import countries

logg = logging.getLogger('registry')

_location_idx = None

script_path = os.path.realpath(os.path.dirname(__file__))
data_path = os.path.join(script_path, 'data')
cache_path = os.path.join(data_path, 'cache')

## @class svdte.registry.DTECat
## @brief Enumeration of all CAT-XXX sections in the official vocabulary in *Catálogos Facturicación Electrónica*.
##
## The values are dynamically assigned. See `CACHEDIR/values.csv`

## @private
DTECat = None

## @class svdte.registry.DTEValue
## @brief Enumeration of all values in the official vocabulary from *Catálogos Facturicación Electrónica*.
## @todo Provide convenience function for reverse lookup to return elements.
## 
## The values are dynamically assigned. See `svdte/data/values.csv`

## @private
DTEValue = None

## @class svdte.registry.DTEValueReverse
## @brief Reverse index of index 1 value of `DTEValue`, used to resolve `DTEValue` from DTE JSON documents.
## @todo Provide convenience function for reverse lookup to return DTEValue elements.
##
## The values are dynamically assigned. See `svdte/data/values.csv`

## @private
DTEValueReverse = None #enum.Enum('DTEValueReverse', vals_r)

## Obsolete, replace with DTEValue
## @private
DTETypeReverse = None #enum.Enum('DTETypeReverse', typs_r)

## Reverse the establishment representation of "Número de Contról" to the reverse lookup value.
## @private
DTECtrlReverse = None 

fields = {}
fieldcount = -1
fieldinfo = []

def __dtecat():
    global DTECat, fields, fieldinfo, fieldcount
    item_path = os.path.join(data_path, 'fields.csv')
    i = 0
    fieldidx = {}
    fields = {}
    fieldinfo = []
    f = open(item_path, 'r')
    while True:
        i += 1
        v = f.readline()
        if len(v) == 0:
            break
        o = v.split(b'\x09'.decode('ascii'))
        if i != int(o[0]):
            raise ValueError('Corrupt registry')
        r = None
        try:
            r = o[3]
        except IndexError:
            continue
        for k in r.split(','):
            k = k.strip()
            k = k.upper()
            if fields.get(k) == None:
                fields[k] = []
            fields[k].append(i)
        fieldinfo.append(o[2])
        k = o[1].split('_', maxsplit=1)[0]
        fieldidx[k] = o[0]
    f.close()
    fieldcount = i

    DTECat = enum.Enum('DTECat', fieldidx)
__dtecat()

def cat_from_key(s):
    """!Resolve `DTECat` from `DTEValue` identifier string.

    @param s identifier string
    @return `DTECat`
    @raise AttributeError Invalid identifier.
    """
    a = s.split('_', maxsplit=1)
    r = None
    try:
        r = getattr(DTECat, a[0])
    except AttributeError:
        pass 
    return r


def cat_from_value(v):
    """!Resolve `DTECat` from `DTEValue`.

    @param v `DTEValue`
    @return `DTECat`
    @raise AttributeError Invalid identifier.
    """
    s = v.name
    return cat_from_key(s)
    

def __dteval():
    global DTEValue, DTEValueReverse, DTETypeReverse
    item_path = os.path.join(cache_path, 'values.csv')
    if not os.path.exists(item_path):
        os.makedirs(cache_path, exist_ok=True)
        i = 0
        fw = open(item_path, 'w')
        for i in range(1, fieldcount+1):
            s = str(i) + '.csv'
            fp = os.path.join(data_path, 'values', s)
            try:
                fr = open(fp, 'r')
            except FileNotFoundError:
                logg.warning('values file {} not found'.format(s))
                continue
            while True:
                v = fr.read()
                if len(v) == 0:
                    break
                fw.write(v)
            fr.close()
        fw.close()
                

    i = 0
    vals = {}
    f = open(item_path, 'r')
    typs_r = {}
    vals_r = {}
    while True:
        i += 1
        v = f.readline()
        if len(v) == 0:
            break
        v = v.split("\t")
        n = int(v[0])
        vals[v[2]] = (n, v[1], v[3].strip(),)
        if n == 2:
            typs_r[v[1]] = v[2]
        k = cat_from_key(v[2])
        try:
            k = k.name
        except AttributeError as e:
            continue
        vals_r[k + '_' + v[1]] = v[2]
    f.close()
    
    for v in countries:
        k = 'COUNTRY_' + v.alpha_2
        vals[k] = (20, v.alpha_2, v.name,)

    DTEValue = enum.Enum('DTEValue', vals)
    DTEValue.UNIT_DEFAULT = DTEValue.UNIT_OTHER

    # The EST key has an additional abstration in numero de control
    # this association is not explicit in the regular index
    # why make things easy, eh?
    for v in [
            ('S', 'EST_BRANCH',),
            ('M', 'EST_HEAD',),
            ('B', 'EST_INDOOR',),
            ('P', 'EST_OUTDOOR',),
            ]:
        vals_r['EST_' + v[0]] = v[1]

    DTEValueReverse = enum.Enum('DTEValueReverse', vals_r)
    DTETypeReverse = enum.Enum('DTETypeReverse', typs_r)

__dteval()


class DTECtrl(enum.Enum):
    """!Control identfiers for _Número de Control_.
    
    Corresponds to @ref svdte::dte::registry::DTECat "svdte.dte.DTECat.EST".

    Concerns the first character of third character group in the _Número de Control_ (The `X` in `DTE-03-X000....`).

    The enumeration keys are mapped to values from `CAT-009` in *Catálogos Facturicación Electrónica*.

    @todo Generate dynamically from the csv source file.
    """
    EST01 = 'S'
    EST02 = 'M'
    EST04 = 'B'
    EST07 = 'P'


def location_link(s):
    """!Resolve municipality and department pair from district for use in locations, according to DTE 2.0.

    Will load the index into memory on first call.

    @param s district string identifier to look up.
    @return A 2-element tuple containing the municipality and department, in that order.
    @todo Use DTEValue as argument.
    """
    global _location_idx
    if _location_idx == None:
        _location_idx = {}
        fp = os.path.join(data_path, 'values_link.csv')
        f = open(fp, 'r')
        o = csv.reader(f, delimiter="\t")
        for v in o:
            _location_idx[v[0]] = (v[1], v[2],)
        f.close()
    return _location_idx[s]


def version_for(typ):
    """!Get the schema version for the given document type, according to DTE 2.0.

    @param typ Document type as `DTEValue` of type `DTECat.DOC`.
    @return version integer, in range 1-4.
    @todo Allow for legacy lookups.
    """
    version = 4
    if typ in [DTEValue.DOC_FE, DTEValue.DOC_FSEE]:
        version = 2
    return version


def is_fiscal(typ):
    """!Whether or not a document type is a "fiscal" document, for which (some) taxes may be deductible.
    
    @param typ Document type as `DTEValue` of type `DTECat.DOC`.
    @return True if is fiscal, False if not.
    """
    return typ in [DTEValue.DOC_CCFE]
