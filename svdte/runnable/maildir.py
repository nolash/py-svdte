import logging
import argparse
import email.parser
import os
import uuid
import mimetypes
import json

from svdte.dte import DTE, DTESeal, DTEValue
from svdte import ValidationType

logging.basicConfig(level=logging.WARNING)
logg = logging.getLogger()


ST_MAIL_MULTIPART = 1 << 0
ST_MAIL_FILENAME = 1 << 1
ST_MAIL_PAIR = 1 << 2
ST_MAIL_PAIR_NAME_MATCH = 1 << 3
ST_MAIL_JSON_NOMATCH = 1 << 4
ST_MAIL_JSON_ALIKE = 1 << 5
ST_MAIL_JSON_VALID = 1 << 6
ST_MAIL_GUESS = 1 << 7
ST_MAIL_PDF = 1 << 8


def prepare_dir(base, session_id=None):
    uu = session_id
    if uu == None:
        uu = str(uuid.uuid4())
    dp = os.path.join(base, uu, 'latest')
    os.makedirs(dp, exist_ok=False)
    dp = os.path.join(base, uu, 'legacy')
    os.makedirs(dp, exist_ok=False)
    dp = os.path.join(base, uu, 'pass')
    os.makedirs(dp, exist_ok=False)
    dp = os.path.join(base, uu, 'dup')
    os.makedirs(dp, exist_ok=False)
    dp = os.path.join(base, uu, 'attach')
    os.makedirs(dp, exist_ok=False)
    dp = os.path.join(base, 'ref')
    os.makedirs(dp, exist_ok=True)
    return (os.path.join(base, uu), uu,)


def process_mail_feed(f, odp, session_id=None):
    parser = email.parser.FeedParser()
    for v in f:
        if len(v) == 0:
            break
        parser.feed(v)
    o = parser.close()
    process_mail(o, odp, session_id=session_id)


def process_mail_io(f, odp, session_id=None):
    parser = email.parser.BytesParser()
    o = parser.parse(f)
    process_mail(o, odp, session_id=session_id)


def process_mail(msg, odp, session_id=None):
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
            if DTE.fingerprint(b): 
                st |= ST_MAIL_JSON_ALIKE
            else:
                logg.debug('no valid json fingerprint')
                st |= ST_MAIL_JSON_NOMATCH
                continue
            try:
                dte = DTE.imprt(b, validation_type=ValidationType.PASS)
                st |= ST_MAIL_JSON_VALID
                logg.info('have dte (json) {} {}'.format(slug, dte))
                o_json_valididx = len(o_json)-1
            except ValueError as e:
                logg.debug('invalid json: {}'.format(e))
            except Exception as e:
                logg.debug('json parse fail: {}'.format(e))
        else:
            logg.info('skip file {} type {}'.format(fn, typ))

    if dte == None:
        logg.debug('dte not set, try remanining unknown attachments')
        for v in o_unk:
            s = v[1]
            o = None
            if isinstance(s, bytes):
                try:
                    s = s.decode('utf-8-sig')
                except UnicodeDecodeError:
                    s = s.decode('latin-1')
            try:
                json.loads(s)
                o_json.append((v[0], s,))
            except Exception as e:
                logg.debug('not json {}'.format(v[0]))
                continue
            try:
                dte = DTE.imprt(b, validation_type=ValidationType.PASS)
            except Exception as e:
                logg.debug('unknown asset parse fail {}'.format(e))
            if dte != None:
                logg.debug('have dte (octets) {} {}'.format(v[0], dte))
                o_json_valididx = len(o_json)-1
            st |= ST_MAIL_JSON_ALIKE

    if dte == None:
        logg.debug('not a DTE')
        return

    v = dte.get_sourcetype()
    dn = v.name.lower()

    #cmp = ST_MAIL_PDF | ST_MAIL_JSON_ALIKE
    #cmp = ST_MAIL_PDF | ST_MAIL_JSON_VALID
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

    if st & (ST_MAIL_JSON_VALID | ST_MAIL_JSON_ALIKE):
        fp = os.path.join(odp, dn, slug + '.json')
        dup = False
        emit = dte.get_emitter()
        if os.path.exists(fp):
            logg.warning('duplicate file for {}'.format(slug))
            fp = os.path.join(odp, dn, slug + '.json-' + str(uuid.uuid4()))
            dup = True
        if st & ST_MAIL_JSON_VALID:
            #o = dte.serialize()
            b = o_json[o_json_valididx][1]
            o = json.loads(b)
            s = json.dumps(o)
            f = open(fp, 'w')
            f.write(s)
            f.close()
        elif st & ST_MAIL_JSON_ALIKE:
            s = o_json[0][1]
            f = open(fp, 'w')
            f.write(s)
            f.close()
        if not dup:
            raise NotImplementedError('dte ctrl import does not work')
            ctrl = dte.get_ctrl(compressed=True)
            fn_src = '{}-{}-{}.json'.format(dte.get_uu(), emit.get_tax_number(), ctrl.hex())
            fp_src = os.path.join(odp, '..', 'ref', fn_src)
            fp = os.path.join('..', session_id, dn, slug + '.json')
            os.symlink(fp, fp_src)

        if st & ST_MAIL_PDF:
            for i, v in enumerate(o_pdf):
                raise NotImplementedError('dte ctrl import does not work')
                ctrl = dte.get_ctrl(compressed=True)
                fn_src = '{}-{}-{}.pdf'.format(dte.get_uu(), emit.get_tax_number(), ctrl.hex())
                fp_src = os.path.join(odp, '..', 'ref', fn_src)
                if not os.path.exists(fp_src):
                    fn = '{}-{}.pdf'.format(slug, i)
                    fp = os.path.join(odp, 'attach', fn)
                    f = open(fp, 'wb')
                    b = o_pdf[i][1]
                    f.write(b)
                    f.close()
                    fp = os.path.join('..', session_id, 'attach', fn)
                    os.symlink(fp, fp_src)

    if st & (ST_MAIL_JSON_VALID | ST_MAIL_JSON_ALIKE):
        m_fp = os.path.join(odp, 'addresses.txt')
        m_f = open(m_fp, 'a')
        m_f.write(m_from[1] + "\n")
        logg.info('valid data from {}'.format(m_from[1]))
        m_f.close()


def main():
    argp = argparse.ArgumentParser()
    argp.add_argument('-v', action='count', default=0, help='Verbosity')
    argp.add_argument('--session-id', dest='session_id', type=str, default=str(uuid.uuid4()), help='Parsing session id')
    argp.add_argument('-d', type=str, help='Output dir')
    argp.add_argument('maildir', type=str, help='maildir to process')
    args = argp.parse_args()

    if args.v == 1:
        logg.setLevel(logging.INFO)
    elif args.v > 1:
        logg.setLevel(logging.DEBUG)

    dp = os.path.expanduser(args.maildir)
    (odp, session_id) = prepare_dir(args.d, session_id=args.session_id)

    for fn in os.listdir(dp):
        fp = os.path.join(dp, fn)
        f = open(fp, 'rb')
        process_mail_io(f, odp, session_id=session_id)
        f.close()


if __name__ == '__main__':
    main()
