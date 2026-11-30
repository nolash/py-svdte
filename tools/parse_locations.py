import sys
import enum
import logging
import os
import json

from svdte.dte.registry import data_path, cache_path
from svdte.dte import DTECat

logging.basicConfig(level=logging.DEBUG)
logg = logging.getLogger()


class CatTable(enum.IntEnum):
    DISTRICT = 8
    DEP = 12
    MUNICIPALITY = 13


def dedecorate(v):
    v = v.replace('É', 'E')
    v = v.replace('È', 'E')
    v = v.replace('Ò', 'O')
    v = v.replace('Ó', 'O')
    v = v.replace('Á', 'A')
    v = v.replace('À', 'A')
    v = v.replace('Í', 'I')
    v = v.replace('Ì', 'I')
    v = v.replace('Ñ', 'N')
    return v


def to_key(v, cat):
    v = v.upper()
    v = v.replace(' ', '_')
    v = dedecorate(v)
    k = cat.name + '_'
    return k + v


def from_tab(fp, cat, prefixlist=None, w=sys.stdout):
    counts = {}
    idx = [] 
    f = open(fp, 'r')
    i = 0
    c = 0
    while True:
        v = f.readline()
        if len(v) == 0:
            break
        v = v.rstrip()
        v = v.split("\x09")
        r = [None, None, None, None]
        r[0] = int(v[0])
        if r[0] < i:
            i = 0
            c += 1
        k = v[1].upper()
        r[1] = k.replace(' ', '_')
        k = cat.name + '_'
        if prefixlist != None:
            k += prefixlist[c] + '_'
        k = k + dedecorate(r[1])
        if counts.get(k) == None:
            counts[k] = 1
        elif counts[k] > 0:
            s = str(counts[k])
            counts[k] += 1
            logg.info('have dup for {} ({})'.format(k, counts[k]))
            k += '_' + s
        r[1] = k
        r[2] = v[1]
        s = str(cat.value) + "\t" + v[0] + "\t" + r[1] + "\t" + r[2]
        if r[0] != 0:
            k = r[1].split('_', maxsplit=1)
            idx.append(k[1].replace('_', ''))
        i = r[0]
        w.write(s + "\n")
    f.close()
    return idx


def from_json(w=sys.stdout):
    k_dep = {}
    k_dis = {}
    k_mun = {}

    fp = os.path.join(data_path, 'catalogo_geo_dte_v2.json')
    f = open(fp, 'r')
    o = json.load(f)
    f.close()
    fp = os.path.join(cache_path, 'values_link.csv')
    f = open(fp, 'w')
    for v in o['indice_por_nombre']:
        dep = v['dte']['departamento']
        if dep == '00':
            continue
        mun = v['dte']['municipio']
        dis = v['dte']['distrito']
        k = to_key(v['distrito_nombre'], DTECat.DISTRICT)
        k_dis[v['dte']['distrito'] + ',' + k] = (k, v['distrito_nombre'])
        dis = k
        k = to_key(v['municipio_nombre'], DTECat.MUNICIPALITY)
        k_mun[v['dte']['municipio'] + ',' + k] = (k, v['municipio_nombre'])
        mun = k
        k = to_key(v['departamento_nombre'], DTECat.DEP)
        k_dep[v['dte']['departamento']] = (k, v['departamento_nombre'])
        dep = k
        s = "{}\t{}\t{}".format(dis, mun, dep)
        f.write(s + "\n")
    f.close()

    v = DTECat.DISTRICT.value
    fp = os.path.join(data_path, 'values', str(v) + '.csv')
    f = open(fp, 'w')
    for k in k_dis.keys():
        a = k.split(',')
        s = "{}\t{}\t{}\t{}\n".format(
                v,
                a[0],
                k_dis[k][0],
                k_dis[k][1],
                )
        f.write(s)
    f.close()

    v = DTECat.MUNICIPALITY.value
    fp = os.path.join(data_path, 'values', str(v) + '.csv')
    f = open(fp, 'w')
    for k in k_mun.keys():
        a = k.split(',')
        s = "{}\t{}\t{}\t{}\n".format(
                DTECat.MUNICIPALITY.value,
                a[0],
                k_mun[k][0],
                k_mun[k][1],
                )
        f.write(s)
    f.close()

    v = DTECat.DEP.value
    fp = os.path.join(data_path, 'values', str(v) + '.csv')
    f = open(fp, 'w')
    for k in k_dep.keys():
        s = "{}\t{}\t{}\t{}\n".format(
                DTECat.DEP.value,
                k,
                k_dep[k][0],
                k_dep[k][1],
                )
        f.write(s)
    f.close()


if __name__ == '__main__':
    #from_tab(sys.argv[1], CatTable.DEP)
    #from_tab(sys.argv[2], CatTable.DISTRICT)
    #from_tab(sys.argv[3], CatTable.MUNICIPALITY)
    from_json()
