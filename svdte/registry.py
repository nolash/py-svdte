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


def cat_from_key(s):
    a = s.split('_', maxsplit=1)
    r = None
    try:
        r = getattr(DTECat, a[0])
    except AttributeError:
        pass 
    return r


def cat_from_value(v):
    s = v.name
    return cat_from_key(s)
    

## @class svdte.registry.DTECat
## @brief Enumeration of all CAT-XXX sections in the official vocabulary in *Catálogos Facturicación Electrónica*.
##
## The values are dynamically assigned. See `CACHEDIR/values.csv`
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
        logg.debug('typsr {}'.format(v[1]))
    k = cat_from_key(v[2])
    try:
        k = k.name
    except AttributeError as e:
        continue
    vals_r[k + '_' + v[1]] = v[2]
    logg.info('valsr {}'.format(v[2]))
f.close()

DTEValue = enum.Enum('DTEValue', vals)
DTEValueReverse = enum.Enum('DTEValueReverse', vals_r)
DTETypeReverse = enum.Enum('DTETypeReverse', typs_r)
DTEValue.UNIT_DEFAULT = DTEValue.UNIT_OTHER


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


## @class svdte.registry.DTEValue
## @brief Enumeration of all values in the official vocabulary from *Catálogos Facturicación Electrónica*.
## 
## The values are dynamically assigned. See `svdte/data/values.csv`

for v in countries:
    k = 'COUNTRY_' + v.alpha_2
    vals[k] = (20, v.alpha_2, v.name,)


# ccf json generate
#item_path = os.path.join(data_path, 'schema', 'v4', 'fe-ccf-v4.json')
#o = schema_file_to_dict(item_path)


def location_link(s):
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
    version = 4
    if typ in [DTEValue.DOC_FE, DTEValue.DOC_FSEE]:
        version = 2
    return version


def is_fiscal(typ):
    return typ in [DTEValue.DOC_CCFE]
