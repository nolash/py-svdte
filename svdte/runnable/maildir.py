import logging
import argparse
import email.parser
import os
import uuid
import mimetypes
import json

from svdte.dte import DTE, DTESeal, DTEValue

logging.basicConfig(level=logging.WARNING)
logg = logging.getLogger()


ST_MAIL_MULTIPART = 1 << 0
ST_MAIL_FILENAME = 1 << 1
ST_MAIL_PAIR = 1 << 2
ST_MAIL_PAIR_NAME_MATCH = 1 << 3
ST_MAIL_JSON_ALIKE = 1 << 4
ST_MAIL_JSON_VALID = 1 << 5
ST_MAIL_GUESS = 1 << 6
ST_MAIL_PDF = 1 << 7


def prepare_dir(base):
    uu = str(uuid.uuid4())
    dp = os.path.join(base, uu, 'ok')
    os.makedirs(dp, exist_ok=False)
    dp = os.path.join(base, uu, 'error')
    os.makedirs(dp, exist_ok=False)
    return os.path.join(base, uu)


def process_mail_feed(f, odp):
    parser = email.parser.FeedParser()
    for v in f:
        if len(v) == 0:
            break
        parser.feed(v)
    o = parser.close()
    process_mail(o, odp)


def process_mail_io(f, odp):
    parser = email.parser.BytesParser()
    o = parser.parse(f)
    process_mail(o, odp)


def process_mail(msg, odp):
    st = 0
    logg.debug('process mail from {} subject {}'.format(msg.get('From'), msg.get('Subject')))
    if not msg.is_multipart():
        logg.debug('skip non-multipart')
    st |= ST_MAIL_MULTIPART

    o_pdf = []
    o_json = []
    o_unk = []
    o_json_valididx = 0
    dte = None
    for oo in msg.walk():
        typ = oo.get_content_type()
        fn = oo.get_filename()
        if fn == None:
            logg.debug('missing filename in part')
            continue
        st |= ST_MAIL_FILENAME
        logg.debug('found filename {}'.format(fn))
        (slug, ext) = os.path.splitext(fn)

        unk = False
        if typ == 'application/octet-stream':
            logg.debug('check octetstream {}'.format(slug))
            b = oo.get_payload(decode=True)
            typ = mimetypes.guess_type(fn)[0]
            o_unk.append((slug, b,))
            unk = True
        elif typ == 'application/pdf':
            logg.debug('check pdf {}'.format(slug))
            b = oo.get_payload(decode=True)
            o_pdf.append((slug, b,))
            if unk:
                st |= ST_MAIL_GUESS
            st |= ST_MAIL_PDF
        elif typ == 'application/json':
            logg.debug('check json {}'.format(slug))
            b = oo.get_payload(decode=True)
            o_json.append((slug, b,))
            if unk:
                st |= ST_MAIL_GUESS
            dte = None
            if DTE.fingerprint(b): 
                st |= ST_MAIL_JSON_ALIKE
            try:
                dte = DTE.imprt(b, allow_legacy=True)
                st |= ST_MAIL_JSON_VALID
                logg.info('valid json found')
                o_json_valididx = len(o_json)-1
            except ValueError as e:
                logg.debug('invalid json: {}'.format(e))
            except Exception as e:
                logg.debug('json parse fail: {}'.format(e))
        else:
            logg.info('skip file {} type {}'.format(fn, typ))

    if not st & (ST_MAIL_JSON_ALIKE | ST_MAIL_JSON_VALID):
        for v in o_unk:
            s = v[1]
            o = None
            try:
                json.loads(s)
                o_json.append((v[0], s,))
            except Exception as e:
                logg.debug('not json {}'.format(s))
                continue
            try:
                dte = DTE.imprt(s)
            except:
                pass
            if dte != None:
                o_json_valididx = len(o_json)-1
            st |= ST_MAIL_JSON_ALIKE

    #cmp = ST_MAIL_PDF | ST_MAIL_JSON_ALIKE
    #cmp = ST_MAIL_PDF | ST_MAIL_JSON_VALID
    dn = 'error'
    cmp = ST_MAIL_JSON_VALID | ST_MAIL_JSON_ALIKE
    if st & cmp:
        if st & ST_MAIL_PDF:
            st |= ST_MAIL_PAIR
            if o_pdf[0][0] == o_json[o_json_valididx][0]:
                logg.debug('pdf and json match basename {}'.format(slug))
                st |= ST_MAIL_PAIR_NAME_MATCH
        r = email.header.decode_header(msg.get('Subject'))
        m_from = email.utils.parseaddr(msg.get('From'))
        m_subject = r[0][0]
        if isinstance(m_subject, bytes):
            try:
                m_subject = m_subject.decode(r[0][1])
            except TypeError:
                try:
                    m_subject = m_subject.decode('utf-8')
                except UnicodeError:
                    m_subject = m_subject.decode('latin1')
        logg.debug('From: {} Date: {} Subject: {} Message-ID: {}'.format(m_from, msg.get('Date'), m_subject, msg.get('Message-ID')))

#     if st & ST_MAIL_JSON_VALID | ST_MAIL_JSON_ALIKE:
#        #s = clean_json(o_json[0][1])
#        #o = json.loads(s)
#
#        adapter = ctx.get('adapter')
#        dn = 'ok'
#        have_ref = False
#        try:
#            o = adapter.parse(o, allow_missing=True)
#        except ValueError as e:
#            logg.error('valueerr: {}'.format(e))
#            o = None
#            dn = 'error'
#        except KeyError as e:
#            logg.error('keyerr: {}'.format(e))
#            o = None
#            dn = 'error'
#        except TypeError as e:
#            logg.error('typeerr: {}'.format(e))
#            o = None
#            dn = 'error'
#        except FileExistsError as e:
#            logg.debug(str(e))
#            return
#
#        if o:
#            ref = o.entry.get_ref()
#            if o.attach_count == 0:
#                v = o_pdf[0][1]
#                f = io.BytesIO(v)
#                asset = Asset.from_io(f, None, mimetype='application/pdf', ref=ref, slug=slug)
#                k = asset.get_digest()
#                ctx.resolver.put(k, v)
#                try:
#                    ctx.store.add_asset(asset)
#                    logg.info('add pdf asset {} for ref {}'.format(asset, ref))
#                except FileExistsError:
#                    logg.debug('skip storing existing asset {}'.format(asset))
#                slug = ref
#                o.entry.attach(asset)
    if st & ST_MAIL_JSON_VALID:
        dn = 'ok'
        o = dte.serialize()
        s = json.dumps(o)
        fp = os.path.join(odp, dn, slug + '.json')
        f = open(fp, 'w')
        f.write(s)
        f.close()
    elif st & ST_MAIL_JSON_ALIKE:
        b = o_json[0][1]
        fp = os.path.join(odp, dn, slug + '.json')
        f = open(fp, 'wb')
        f.write(b)
        f.close()

    if st & (ST_MAIL_JSON_VALID | ST_MAIL_JSON_ALIKE):
        m_fp = os.path.join(odp, 'addresses.txt')
        m_f = open(m_fp, 'a')
        m_f.write(m_from[1] + "\n")
        logg.info('valid data from {}'.format(m_from[1]))
        m_f.close()


def main():
    argp = argparse.ArgumentParser()
    argp.add_argument('-v', action='count', default=0, help='Verbosity')
    argp.add_argument('-d', type=str, help='Output dir')
    argp.add_argument('maildir', type=str, help='maildir to process')
    args = argp.parse_args()

    if args.v == 1:
        logg.setLevel(logging.INFO)
    elif args.v > 1:
        logg.setLevel(logging.DEBUG)

    dp = os.path.expanduser(args.maildir)
    odp = prepare_dir(args.d)

    for fn in os.listdir(dp):
        fp = os.path.join(dp, fn)
        f = open(fp, 'rb')
        process_mail_io(f, odp)
        f.close()


if __name__ == '__main__':
    main()
