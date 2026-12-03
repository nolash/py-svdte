import logging

from usawa.cli.entry import EntrySession

logg = logging.getLogger('adapter.usawa')


class UsawaAdapter:

    def __init__(self, local_ctx, remote_ctx):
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
            raise ValueError('we are neither emitter nor recipient')

        heading = None
        if role == 1:
            heading = recipient.get_name()
        elif role == 2:
            heading = emitter.get_name()
            
        ref = dte.get_uu()
        extref = ref
        description = dte.get_description()
        dt = dte.get_datetime()
        o = EntrySession(self.ctxr, entry=ref, heading=heading, description=description, dt=dt, extref=extref)
        logg.debug('have entrysession {}'.format(o))
