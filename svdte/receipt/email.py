import smtplib
import email.message
import email.utils
import logging

from .base import ReceiptBase
from svdte import version_string
from svdte.locale import tr as _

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

        return r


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
        msg = email.message.EmailMessage()
        logg.debug('ctx  {}'.format(ctx))
        msg.add_header('From', ctx['sender'])
        msg.add_header('Date', email.utils.formatdate(localtime=True))
        msg.add_header('Content-Type', 'multipart/mixed')
        msg.add_header('Reply-to', '<' + ctx['reply'] + '>')
        msg.add_header('X-GENERATOR', 'py-svdte ' + version_string())

        uu = dte.get_uu()
        emitter = dte.get_emitter()
        s = _('DTE submission') + ' ' + uu + ' ' + _('from') + ' ' + str(emitter)
        msg.add_header('Subject', s)

        s = 'hey ho'
        msg.add_attachment(s, subtype='plain', disposition='inline')
        s = dte.export_finalized()
        msg.add_attachment(s.encode('utf-8'), 'application', 'json', disposition='attachment')
        r = msg.as_string()
        logg.debug('mesgasstring {}'.format(r))
        return r


    def send(self, dte, recipients=[]):
        origin = self.cfg.get('RECEIPT_EMAIL_SELF')
        user = self.cfg.get('RECEIPT_EMAIL_USER')
        pw = self.cfg.get('RECEIPT_EMAIL_PASS')
        sender = self.cfg.get('RECEIPT_EMAIL_SENDER')
        if len(recipients) == 0:
            v = self.cfg.get('RECEIPT_EMAIL_FALLBACK_RECIPIENT')
            if v == None or len(v) == 0:
                raise AttributeError('no recipients')
            recipients = [v]

        s = self.cfg.get('RECEIPT_EMAIL_SENDER_NAME')
        if s == None or len(s) == 0:
            s = self.cfg.get('RECEIPT_EMAIL_SENDER')
        s = '"' + s + '"' + ' <' + self.cfg.get('RECEIPT_EMAIL_SENDER') + '>'
        ctx = {
            'sender': s,
            'reply': sender,
                }
        msg = self.render(dte, ctx=ctx)
        self.conn.helo(origin)
        try:
            self.conn.login(user, pw)
        except smtplib.SMTPNotSupportedError:
            logg.info('no auth supported, trying without')
        
        self.conn.sendmail(sender, recipients, msg)
        self.conn.quit()
