"""!Discoverability helpers for finding enumerated values from their labels or textual descriptions.

Loads predefined indices for builtin enumerated values.

The indices are not bundled with the code. If they are missing, they will be generated on the first instantiation.
"""
import os
import csv
import pickle
import logging

from whoosh.analysis import LanguageAnalyzer
from fm_index import MultiFMIndex

from svdte.registry import data_path, cat_from_key, cache_path


logg = logging.getLogger('search')


class Search:
    """!Instantiates a search index, loading all predefined indices.
    """
    
    __loadstate = 0

    def __init__(self):
        self.idx = {}
        self.idxn = None
        self.k = []
        self.__load()


    def get(self, v, typ=None):
        """!Search for a description match in the string index.

        If type is given, only matches for that key will be returned.

        @param v string to search for
        @param typ a `svdte.registry.DTECat` prefix to search for.
        @return Array of matching `svdte.registry.DTEValue` entries.
        """
        a = self.idx.get(v)
        if a == None:
            return []
        if typ == None:
            return a
        r = []
        for v in a:
            if typ == cat_from_key(v):
                r.append(v)
        return r


    def get_name(self, v, typ=None):
        """!Search for a name match in the string index.
    
        @todo Remember how this differs from `get` %).
        @see `Search.get`
        """
        r = []
        for k in self.idxn.locate(v).keys():
            v = self.k[k]
            if typ != None:
                if typ != cat_from_key(v):
                    continue
            r.append(self.k[k])
        return r


    def __load(self):
        try:
            self.__load_cache()
            logg.info('loaded from cache')
            return
        except FileNotFoundError:
            pass
        analyzer = LanguageAnalyzer('es')
        self.__load_values(analyzer)
        self.__save_cache()


    def __load_cache(self):
        fp = os.path.join(cache_path, 'search.dat')
        f = open(fp, 'rb')
        self.idx = pickle.load(f)
        f.close()

        fp = os.path.join(cache_path, 'name.dat')
        f = open(fp, 'rb')
        self.idxn = pickle.load(f)
        f.close()

        fp = os.path.join(cache_path, 'namekeys.dat')
        f = open(fp, 'rb')
        self.k = pickle.load(f)
        f.close()
       

    def __index_name(self, v, ln):
        #self.idx.setdefault(v[3].lower(), []).append(v[2])
        #logg.debug('name indexed {} {}'.format(v[3], v[2]))
        self.k.append(v[2])
        ln.append(v[3].lower())


    def __process_name(self, ln):
        self.idxn = MultiFMIndex(ln)


    def __index_stanza(self, v, analyzer):
        r = [s.text for s in analyzer(v[3])]
        for i, s in enumerate(r):
            self.idx.setdefault(s.lower(), []).append(v[2])


    def __load_values(self, analyzer):
        if Search.__loadstate & 1:
            return
        fp = os.path.join(cache_path, 'values.csv')
        f = open(fp, 'r')
        o = csv.reader(f, delimiter="\t")
        ln = []
        for v in o:
            if int(v[0]) in [8, 12, 13, 20]:
                self.__index_name(v, ln)
                continue
            self.__index_stanza(v, analyzer)
        self.__process_name(ln)
        f.close()
        Search.__loadstate |= 1


    def __save_cache(self):
        os.makedirs(cache_path, exist_ok=True)

        fp = os.path.join(cache_path, 'search.dat')
        f = open(fp, 'wb')
        pickle.dump(self.idx, f)
        f.close()

        fp = os.path.join(cache_path, 'name.dat')
        f = open(fp, 'wb')
        pickle.dump(self.idxn, f)
        f.close()

        fp = os.path.join(cache_path, 'namekeys.dat')
        f = open(fp, 'wb')
        pickle.dump(self.k, f)
        f.close()
