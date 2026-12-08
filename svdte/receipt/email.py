import smtplib
import email
import logging

from .base import ReceiptBase

logg = logging.getLogger('receipt.email')


class ReceiptEmail(ReceiptBase):

    def __init__(self, cfg):
        super(ReceiptEmail, self).__init__(cfg)
        self.host = cfg.get('RECEIPT_EMAIL_HOST') 
        self.port = int(cfg.get('RECEIPT_EMAIL_PORT'))
        ssl = cfg.get('RECEIPT_EMAIL_SSL').casefold()
        if ssl == 'ssl':
            self.ssl = 2
        elif ssl == 'starttls':
            self.ssl = 1
        elif ssl[:2] == 'no' or ssl == None:
            self.ssl = 0
        else:
            raise ValueError('invalid SSL value in config')
        self.conn = None
        self.__renders = None


    def render(self, dte, ctx=None):
        renders = self.__renders
        if renders == None:
            renders = [self.__plainrender]

        r = None
        for fu in renders:
            r = fu(r, dte, ctx=ctx)


    def connect(self):
        logg.debug('host {} port {}'.format(self.host, self.port))
        if self.ssl < 2:
            self.conn = smtplib.SMTP(self.host, self.port)
        else:
            self.conn = smtplib.SMTP_SSL(self.host, self.port)
        if bool(self.cfg.get('RECEIPT_DEBUG')):
            self.conn.set_debuglevel(2)
        v = self.conn.noop()
        logg.debug('email probe {} {} (ssl={}): {}'.format(self.host, self.port, self.ssl, v))
        return True



    def add_render(self, render):
        self.__renders.append(render)



    def __plainrender(self, out, dte, ctx=None):
        if out != None:
            logg.warning('skip plainrender on already rendered object')
            return out
        

    def send(self, dte, recipients=[]):
        s = self.cfg.get('RECEIPT_EMAIL_SELF')
        user = self.cfg.get('RECEIPT_EMAIL_USER')
        pw = self.cfg.get('RECEIPT_EMAIL_PASS')
        sender = self.cfg.get('RECEIPT_EMAIL_FROM')
        if len(recipients) == None:
            v = self.cfg.get('RECEIPT_EMAIL_FALLBACK_RECIPIENT')
            if v == None or len(v) == 0:
                raise AttributeError('no recipients')
            recipients = [v]

        msg = self.render(dte)
        self.conn.helo(s)
        try:
            self.conn.login(user, pw)
        except smtplib.SMTPNotSupportedError:
            logg.info('no auth supported, trying without')
        self.conn.sendmail(sender, recipients, msg)
        self.conn.quit()
