import logging

from usawa import Entry, EntryPart, Asset
from usawa.cli.entry import EntrySession
from usawa.account import AccountType, Account
from usawa.asset import Asset

from svdte.registry import DTEValue
from svdte.error import IrrelevantEntityError

logg = logging.getLogger('adapter.usawa')


def tax_account_path(unit):
    return Account(unit, AccountType.asset, tax_account).to_path()


class UsawaAdapter:

    def __init__(self, local_ctx, remote_ctx, tax_account='IVA'):
        self.tax_account = tax_account
        self.ctxl = local_ctx
        self.ctxr = remote_ctx
        

    def parse(self, dte):
        emitter = dte.get_emitter()
        recipient = dte.get_recipient()
        us = self.ctxl.emitter()
        role = 0
        if us.is_same(emitter):
            role = 1
        else:
            if us.is_same(recipient):
                role = 2
        if role == 0:
            raise IrrelevantEntityError('we are neither emitter nor recipient')

        heading = None
        if role == 1:
            heading = recipient.get_name()
        elif role == 2:
            heading = emitter.get_name()
            
        ref = dte.get_uu()
        unit = dte.get_account_unit()
        extref = ref
        description = dte.get_description()
        dt = dte.get_datetime()
        tax = dte.get_tax_typ(DTEValue.TAX_VAT)
        tax = tax.get_total()
        lines = []
        for v in dte:
            lines.append(str(v))
        o = EntrySession(self.ctxr, entry=ref, ref=ref, lines=lines, heading=heading, description=description, dt=dt, extref=extref, amount=dte.get_gross())

        if len(o.entry.credit) == 0:
            logg.debug('have entrysession {} unit {} tax {}'.format(o, unit, tax))
            v = self.ctxr.uidx.val(unit, tax)
            account = Account.from_path(self.tax_account, sym=unit, typ=AccountType.asset)
            part = EntryPart(account, v[0])
            o.entry.add_part(part)

        return o
