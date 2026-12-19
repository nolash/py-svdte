import random

from faker import Faker
from faker.providers import BaseProvider, company, phone_number
from faker_ecommerce import EcommerceProvider


class SVDTEFakeProvider(BaseProvider):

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


class SVDTEFaker(Faker):

    def __init__(self, *args, **kwargs):
        super(SVDTEFaker, self).__init__('es_ES')
        self.add_provider(company)
        self.add_provider(phone_number)
        self.add_provider(EcommerceProvider)
        self.add_provider(SVDTEFakeProvider)
