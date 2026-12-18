import smtplib
import email.message
import email.utils
import logging

from .base import ReceiptBase, ReceiptFlag
from svdte import version_string
from svdte.locale import tr as _

logg = logging.getLogger('receipt.email')


class ReceiptEmail(ReceiptBase):

    def __init__(self, cfg, render=None):
        super(ReceiptEmail, self).__init__(cfg, render=render)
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


    def render(self, dte, extra=None):
        render = self.renderer
        if render == None:
            render = self.__plainrender

        #r = None
        #for fu in renders:
        #    r = fu(r, dte, ctx=ctx)
        #r = render(r, dte, extra=None)
        flags = ReceiptFlag.PLAIN | ReceiptFlag.FORMATTED | ReceiptFlag.EXPORT | ReceiptFlag.PRINTABLE
        r = render(dte, render_mode=flags, extra=extra)
        return r


    def probe(self):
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


    def __plainrender(self, dte, render_mode=None, extra=None):
        msg = email.message.EmailMessage()
        logg.debug('extra  {}'.format(extra))
        msg.add_header('From', extra['sender'])
        msg.add_header('Date', email.utils.formatdate(localtime=True))
        msg.add_header('Content-Type', 'multipart/mixed')
        msg.add_header('Reply-to', '<' + extra['reply'] + '>')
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
        return ('message/rfc822', '7bit', r,)


    def send(self, dte, recipients=[], extra=None):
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
        (mime, enc, msg) = self.render(dte, extra=ctx)
        self.conn.helo(origin)
        try:
            self.conn.login(user, pw)
        except smtplib.SMTPNotSupportedError:
            logg.info('no auth supported, trying without')
        
        self.conn.sendmail(sender, recipients, msg)
        self.conn.quit()
