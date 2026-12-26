import random

from faker import Faker
from faker.providers import BaseProvider, company, phone_number
from faker_ecommerce import EcommerceProvider

from svdte.ident import Ident
from svdte.registry import DTEValue
from svdte.loc import DomesticLocation, Location
from svdte.act import Activity


class SVDTEFakeProvider(BaseProvider):

    def __init__(self, generator):
        super(SVDTEFakeProvider, self).__init__(generator)
        self.acts = []
        self.district = []
        for v in list(DTEValue):
            if v.name.startswith('ACT_'):
                self.acts.append(v)
            if v.name.startswith('DISTRICT_'):
                self.district.append(v)


    def nit(self):
        v = random.randint(10**13, 10**14 - 1)
        s = str(v)
        return '{}-{}-{}-{}'.format(s[:4], s[4:10], s[10:13], s[13:])


    def nrc(self):
        v = random.randint(10**6, 10**7 - 1)
        s = str(v)
        return '{}-{}'.format(s[:6], s[6:])


    def line_product_number(self):
        v = random.randint(1, 10000)
        return str(v)


    def line_price(self):
        v = random.uniform(0.01, 10000.0)
        return '{:.2f}'.format(v)


    def domestic(self):
        i = random.randint(0, len(self.district)-1)
        return DomesticLocation(self.district[i])


    def activity(self):
        i = random.randint(0, len(self.acts)-1)
        return Activity(self.acts[i])


    def ident(self):
        return Ident(DTEValue.IDENT_PASSPORT, '12345678')


class SVDTEFaker(Faker):

    def __init__(self, *args, **kwargs):
        super(SVDTEFaker, self).__init__('es_ES')
        self.add_provider(company)
        self.add_provider(phone_number)
        self.add_provider(EcommerceProvider)
        self.add_provider(SVDTEFakeProvider)


    def foreign(self):
        country = self.country_code()
        address = self.address()
        return Location(country, address=address)

fake = SVDTEFaker()
