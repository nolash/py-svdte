import tempfile

from svdte.config import load_config
from svdte.dte import DTE, DTELine
from svdte.registry import DTEValue
from svdte.entity import TaxEntity, InformalEntity, SelfEntity
from svdte.store import Store, StoreType
from svdte.ctrl import Ctrl
from svdte.tax import Tax
from .mock import *
from .fake import fake

test_path = os.path.realpath(os.path.dirname(__file__))
config_path = os.path.join(test_path, 'config')


class SVDTETestFull:
    
    def setUp(self):
        #self.ident = Ident(DTEValue.IDENT_PASSPORT, '12345678')
        self.ident = fake.ident()
        #self.location = DomesticLocation(DTEValue.DISTRICT_CONCHAGUA)
        self.location = fake.domestic()
        #self.activity = Activity('ACT_ALOJAMIENTO_NCP')
        self.activity = fake.activity()
        store = Store(None, typ=StoreType.MEM)
        self.ctrl = Ctrl(store)

        self.name = fake.name()
        self.email = fake.email()
        self.phone = fake.phone_number()
        self.nrc = fake.nrc()
        self.nit = fake.nit()
        self.emitter = SelfEntity(
                name=self.name,
                email=self.email,
                phone=self.phone,
                ident=self.ident,
                registry_number=self.nrc,
                tax_number=self.nit,
                location=self.location,
                activity=self.activity,
                ctrl=self.ctrl,
                )
        self.queue_path = tempfile.mkdtemp()
        self.cfg = load_config(config_path)
        self.cfg.add(self.queue_path, 'QUEUE_BASE', exists_ok=True)
        self.store = Store(None, typ=StoreType.MEM)


def entity_mock(ctx, taxer=False):
    name = fake.name()
    email = fake.email()
    phone = fake.phone_number()
    ident = fake.ident()
    loc = None
    nrc = None
    nit = None
    act = None
    if taxer:
        nrc = fake.nrc()
        nit = fake.nit()
        loc = fake.domestic()
        act = fake.activity()
    else:
        loc = fake.foreign()

    o = None
    if taxer:
        o = TaxEntity(
                name=name,
                email=email,
                phone=phone,
                registry_number=nrc,
                tax_number=nit,
                location=loc,
                activity=act,
                )   
    else:
        o = InformalEntity(
                name=name,
                email=email,
                phone=phone,
                ident=ident,
                location=loc,
                )
    return o


def dte_mock(ctx, typ=DTEValue.DOC_FE, with_ident=True, with_domestic=True, line_count=1, taxes=[DTEValue.TAX_VAT]):
    ident = None
    loc = None
    act = None

    if with_ident:
        ident = fake.ident()

    if with_domestic:
        loc = fake.domestic()

#    name = fake.company()
#    email = fake.email()
#    phone = fake.phone_number()
#    country = 'SV'
#    registry_number = fake.nrc()
#    tax_number = fake.nit()
#    act = fake.activity()
#  
    o = None
    taxer = False
    if typ in [DTEValue.DOC_CCFE]:
        taxer = True
#        o = InformalEntity(
#                name=name,
#                email=email,
#                phone=phone,
#                ident=ident,
#                location=loc,
#                )
#
#    elif typ in [DTEValue.DOC_CCFE]:
#        o = TaxEntity(
#                name=name,
#                email=email,
#                phone=phone,
#                registry_number=registry_number,
#                tax_number=tax_number,
#                #ident=ident,
#                location=loc,
#                activity=act,
#                )
    o = entity_mock(ctx, taxer=taxer)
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

    return dte
