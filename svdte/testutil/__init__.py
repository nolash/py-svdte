import tempfile
import shutil

from svdte.config import load_config
from svdte.dte import DTE, DTELine
from svdte.registry import DTEValue
from svdte.entity import TaxEntity, InformalEntity, SelfEntity
from svdte.store import Store, StoreType
from svdte.ctrl import Ctrl
from svdte.tax import Tax
from svdte.context import Context
from .mock import *
from .fake import fake

test_path = os.path.realpath(os.path.dirname(__file__))
config_path = os.path.join(test_path, 'config')


class SVDTETestBase:

    def setUp(self):
        self.ctx = Context.from_config_path(config_path)
        self.cfg = self.ctx.cfg


class SVDTETestStore(SVDTETestBase):

    def setUp(self):
        super(SVDTETestStore, self).setUp()
        store = Store(None, typ=StoreType.MEM)
        self.store = Store(None, typ=StoreType.MEM)


class SVDTETestGenerate(SVDTETestStore):
    def setUp(self):
        super(SVDTETestGenerate, self).setUp()
        self.ctx.set_store(self.store)
        self.emitter = self.ctx.emitter()
        self.ctrl = self.emitter.ctrl


class SVDTETestFull(SVDTETestGenerate):
    
    def setUp(self):
        super(SVDTETestFull, self).setUp()
        self.queue_path = tempfile.mkdtemp()
        self.ctx.override_cfg('QUEUE_BASE', self.queue_path)


    def tearDown(self):
        shutil.rmtree(self.queue_path)


def emit_mock(store=None):
    name = fake.name()
    email = fake.email()
    phone = fake.phone_number()
    ident = fake.ident()
    loc = None
    nrc = None
    nit = None
    act = None
    nrc = fake.nrc()
    nit = fake.nit()
    loc = fake.domestic()
    act = fake.activity()

    ctrl = None
    if store != None:
        ctrl = Ctrl(store)

    return SelfEntity(
            name=name,
            email=email,
            phone=phone,
            registry_number=nrc,
            tax_number=nit,
            location=loc,
            activity=act,
            ctrl=ctrl,
            )   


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


def dte_mock(ctx, typ=DTEValue.DOC_FE, with_ident=True, with_domestic=True, line_count=1, taxes=[DTEValue.TAX_VAT], recipient=None):
    ident = None
    loc = None
    act = None

    if with_ident:
        ident = fake.ident()

    if with_domestic:
        loc = fake.domestic()

    if recipient == None:
        taxer = False
        if typ in [DTEValue.DOC_CCFE]:
            taxer = True
        recipient = entity_mock(ctx, taxer=taxer)
    dte = DTE(typ, ctx.emitter(), recipient=recipient)
    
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
