import os
import logging

logg = logging.getLogger('dte')

script_path = os.path.realpath(os.path.dirname(__file__))
data_path = os.path.join(script_path, '..', 'data')
item_path = os.path.join(data_path, 'fields.csv')
i = 0
fields = {}
fieldinfo = []
f = open(item_path, 'r')
while True:
    i += 1
    v = f.readline()
    if len(v) == 0:
        break
    o = v.split(b'\x09'.decode('ascii'))
    r = None
    try:
        r = o[2].upper()
    except IndexError:
        continue
    for k in r.split(','):
        if fields.get(k) == None:
            fields[k] = []
        fields[k].append(i)
    fieldinfo.append(o[1])
f.close()
fieldcount = i


i = 0
vals = {}
item_path = os.path.join(data_path, 'values.csv')
f = open(item_path, 'r')
while True:
    i += 1
    v = f.readline()
    if len(v) == 0:
        break
    v = v.split("\t")
    vals[v[2]] = (int(v[0]), v[1], v[3],)
f.close()
