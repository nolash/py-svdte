import random

from faker import Faker
from faker.providers import BaseProvider, company, phone_number
from faker_ecommerce import EcommerceProvider

from svdte.dte import DTE, DTELine
from svdte.registry import DTEValue
from svdte.ident import Ident
from svdte.loc import DomesticLocation
from svdte.entity import TaxEntity, InformalEntity
from svdte.act import Activity
from svdte.tax import Tax
from .mock import *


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


fake = SVDTEFaker()

def dte_mock(ctx, typ=DTEValue.DOC_FE, with_ident=True, with_domestic=True, line_count=1, taxes=[DTEValue.TAX_VAT]):
    ident = None
    loc = None
    act = None

    if with_ident:
        ident = fake.ident()

    if with_domestic:
        loc = fake.domestic()

    name = fake.company()
    email = fake.email()
    phone = fake.phone_number()
    country = 'SV'
    registry_number = fake.nrc()
    tax_number = fake.nit()
    act = fake.activity()
  
    o = None
    if typ in [DTEValue.DOC_FE]:
        o = InformalEntity(
                name=name,
                email=email,
                phone=phone,
                ident=ident,
                location=loc,
                )

    elif typ in [DTEValue.DOC_CCFE]:
        o = TaxEntity(
                name=name,
                email=email,
                phone=phone,
                registry_number=registry_number,
                tax_number=tax_number,
                #ident=ident,
                location=loc,
                activity=act,
                )
    dte = DTE(typ, ctx.emitter(), recipient=o)
    
    taxlist = []
    for v in taxes:
        taxlist.append(Tax(v))

    total = 0.0
    for i in range(line_count):
        price = fake.line_price()
        number = fake.line_product_number()
        product = fake.product_name()
        v = DTELine(price, number, product, typ=typ)
        for tax in taxlist:
            v.add_tax(tax)
        dte.add_line(v)
        total += float(price)

    dte.add_payment(DTEValue.PAY_CASH, total)
    #recipient = TaxEntity(name='Lewis Skolnick', email='vengeance@nerds.net', phone='+4749494949', country='NO', ident=self.ident, registry_number='132413-2', tax_number='1324-132312-131-2', location=self.location, activity=self.activity)

    return dte
