"""Replay pinned QA assets in a Debug-only full-catalog simulator fixture."""

import argparse
from hashlib import sha256
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import plistlib
import re
import shutil
import ssl
import subprocess
import sys
from threading import Event, Thread
from urllib.request import HTTPSHandler, ProxyHandler, Request, build_opener
from urllib.error import HTTPError

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'store'))
from changdao_release_artifact import CONTENT, ENGLISH_BOOK_SHA256

REPLAY_SCOPES = {
    'de-DE': ('all-regions', 'testGermanPilotPlaysBothTabsAfterOriginOutageAndRelaunch'),
    'fr-FR': ('french-first', 'testFrenchPilotPlaysBothTabsAfterOriginOutageAndRelaunch'),
}

def digest(body):
    return sha256(body).hexdigest()


def verify_replay_media(source, qa, locale='de-DE'):
    """Return one region's pinned chapter-one pilot bytes, without network access."""
    if locale not in REPLAY_SCOPES:
        raise ValueError('Unsupported simulator replay locale')
    qa = qa.resolve(strict=True)
    plan = json.loads((qa/'preview-plan.json').read_bytes())
    readback = json.loads((qa/'cloudflare-receipt.json').read_bytes())
    envelope = json.loads((source/f'app/narration-qa-{locale}.json').read_bytes())
    original = envelope['manifest']
    if (plan.get('kind'), readback.get('kind'), readback.get('bucket'), envelope.get('publicationStatus'),
            original.get('locale')) != ('private-listening-qa-only', 'private-listening-qa-transport',
                                        'changdao-narration-qa', 'private-listening-qa-only', locale) \
            or plan.get('readyForAppStore') is not False or readback.get('readyForAppStore') is not False:
        raise ValueError('Expected the retained private QA plan, catalog and transport receipt')
    receipt = {a['path']: a for a in readback['objects']}
    if len(receipt) != len(readback['objects']):
        raise ValueError('Duplicate object in the private transport receipt')
    rows = [row for row in plan['readings'] if (row['locale'], row['chapter']) == (locale, 1)]
    catalog_rows = [asset for asset in original['assets'] if asset['chapter'] == 1]
    first = {row['mode']: row for row in catalog_rows}
    if len(rows) != 2 or len(catalog_rows) != 2 or set(first) != {'original', 'interpretation'} \
            or {row['mode'] for row in rows} != set(first):
        raise ValueError(f'Expected exactly {locale} chapter 1 Text and Reflection')
    bodies, assets, chunk_count = {}, [], 0
    for row in rows:
        if first[row['mode']] != {key: row[key] for key in ('chapter', 'mode', 'duration', 'scriptSHA256', 'audio', 'timeline')}:
            raise ValueError('Private catalog does not describe the exact replay reading')
        for kind in ('audio', 'timeline'):
            asset = row[kind]
            name = asset['path']
            media = (qa/name).resolve(strict=True)
            if not media.is_relative_to(qa):
                raise ValueError('Asset escaped private evidence directory')
            body = media.read_bytes()
            r = receipt.get(name, {})
            expected = (asset['sha256'], asset['bytes'])
            if (digest(body), len(body)) != expected or (r.get('sha256'), r.get('bytes')) != expected \
                    or r.get('rangeReadback') != 206 or r.get('unauthorized') != 404:
                raise ValueError('Private cloud asset bytes do not match their receipt')
            offset = 0
            for chunk in asset['chunks']:
                size = chunk['size']
                if type(size) is not int or size <= 0 or chunk['offset'] != offset \
                        or offset + size > len(body) or digest(body[offset:offset + size]) != chunk['sha256']:
                    raise ValueError('Private asset chunk bytes do not match the replay catalog')
                offset += size
                chunk_count += 1
            if offset != len(body) or '/'+name in bodies:
                raise ValueError('Expected complete non-duplicate replay asset chunks')
            if kind == 'timeline':
                cue = json.loads(body)
                if (cue['scriptSHA256'], cue['duration']) != (row['scriptSHA256'], row['duration']):
                    raise ValueError('Private cue sheet does not match the replay reading')
            bodies['/'+name] = body
            assets.append({'mode': row['mode'], 'kind': kind, 'bytes': len(body), 'sha256': asset['sha256']})
    return bodies, original, {'kind': 'private-origin-outage-input-readback', 'locale': locale, 'chapter': 1,
                              'assetsChecked': len(assets), 'chunksChecked': chunk_count, 'assets': assets,
                              'iosUIExecuted': False, 'productionApproval': False}


def read_shipped_english(path):
    if not path.is_file():
        raise ValueError('The outage fixture is missing the pinned shipped English book')
    body = path.read_bytes()
    if digest(body) != ENGLISH_BOOK_SHA256:
        raise ValueError('The outage fixture must preserve the exact shipped English book')
    return body


def assemble_replay_content(source, template, output, locale='de-DE'):
    # The private book stage has only new editions; the release-stage resource
    # graph also needs its own English file, even when the test launches German.
    body = read_shipped_english(template/'content/chapters-en.json')
    source_english = source/'content/chapters-en.json'
    if source_english.exists():
        read_shipped_english(source_english)
    if locale == 'fr-FR':
        def manifest_at(root):
            return json.loads((root/'content/content-manifest.json').read_bytes())
        manifest = manifest_at(source)
        found = [e for e in manifest['editions'] if e['locale'] == locale]
        english = [e for e in manifest_at(template)['editions'] if e['locale'] == 'en-US']
        if len(found) != 1 or len(english) != 1 or english[0]['sha256'] != digest(body):
            raise ValueError('Missing pinned French or English content entry')
        filename = f'chapters-{locale}.json'
        book = (source/'content'/filename).read_bytes()
        expected_sha = found[0].get('sha256')
        if expected_sha is not None and expected_sha != digest(book):
            raise ValueError('French content differs from the private review manifest')
        chapters = json.loads(book)['chapters']
        if [row['number'] for row in chapters] != list(range(1, 82)):
            raise ValueError('Expected all 81 private French chapters in canonical order')
        manifest['editions'] = english + found
        output.mkdir()
        (output/filename).write_bytes(book)
        (output/'content-manifest.json').write_text(json.dumps(manifest))
    else:
        shutil.copytree(source/'content', output)
    target = output/'chapters-en.json'
    if not target.exists():
        with target.open('xb') as file:
            file.write(body)
    read_shipped_english(target)


def run(args):
    source, qa = args.stage.resolve(strict=True), args.evidence.resolve(strict=True)
    bodies, original, _ = verify_replay_media(source, qa, args.locale)
    scope, test_name = REPLAY_SCOPES[args.locale]
    devices = json.loads(subprocess.check_output(['xcrun', 'simctl', 'list', 'devices', 'booted', '-j']))['devices']
    if not any(device['udid'] == args.device and device['name'] == 'Chang Dao QA Origin Outage'
               for runtime in devices.values() for device in runtime):
        raise ValueError('Use only a dedicated booted Chang Dao QA Origin Outage simulator')
    stage = Path('.local') / args.output.name
    if stage.resolve() != args.output.resolve() or stage.exists():
        raise ValueError('Choose a fresh direct .local output directory')
    template = args.catalog_template.resolve(strict=True)
    marker = json.loads((template/'content/content-manifest.json').read_bytes())
    if marker.get('contentVersion') != 'ui-fixture-only' or (template/'staging-receipt.json').exists():
        raise ValueError('Use only the existing synthetic catalog fixture, not a release stage')
    catalogs = list((template/'app').glob('narration-catalog-*.json'))
    if len(catalogs) != 6:
        raise ValueError('Expected a six-region full-catalog simulator fixture')
    stage.mkdir(mode=0o700)
    assemble_replay_content(source, template, stage/'content', args.locale)
    (stage/'app').mkdir()
    events = []
    offline = Event()

    class Handler(BaseHTTPRequestHandler):
        protocol_version = 'HTTP/1.1'

        def log_message(self, *_):
            pass

        def respond(self, status, body=b'', headers=()):
            self.send_response(status)
            self.send_header('Content-Length', str(len(body)))
            self.send_header('Cache-Control', 'no-store')
            for name, value in headers:
                self.send_header(name, value)
            self.end_headers()
            self.wfile.write(body)

        def do_POST(self):
            if self.server is control and self.path == '/offline':
                events.append({'event': 'origin-offline'})
                offline.set()
                self.respond(204)
            else:
                self.respond(404)

        def do_GET(self):
            if self.server is not wire:
                self.respond(404)
                return
            unavailable, body, header = offline.is_set(), bodies.get(self.path), self.headers.get('Range')
            status, payload, headers = 503 if unavailable else 404, b'', []
            if not unavailable and body is not None:
                match = re.fullmatch(r'bytes=(\d+)-(\d+)', header or '')
                lo, hi = map(int, match.groups()) if match else (-1, -1)
                if 0 <= lo <= hi < len(body):
                    status, payload = 206, body[lo:hi+1]
                    headers = [('Content-Range', f'bytes {lo}-{hi}/{len(body)}'),
                               ('ETag', f'"{digest(body)}"'), ('Content-Type', 'application/octet-stream')]
                else:
                    status = 416
            events.append({'path': self.path, 'status': status, 'range': header, 'afterOffline': unavailable})
            self.respond(status, payload, headers)

    def call(*command, **kwargs):
        subprocess.run(command, check=True, **kwargs)

    wire, control = [ThreadingHTTPServer(('127.0.0.1', 0), Handler) for _ in range(2)]
    endpoint = f'https://127.0.0.1:{wire.server_port}'
    for path in catalogs:
        catalog = json.loads(path.read_bytes())
        manifest = catalog['manifest']
        manifest['baseURL'] = endpoint
        if args.locale == 'fr-FR' and manifest['locale'] != args.locale:
            continue
        if manifest['locale'] == args.locale:
            first = {a['mode']: a for a in original['assets'] if a['chapter'] == 1}
            manifest.update({k: original[k] for k in ('voiceID', 'voiceName', 'contentVersion')})
            manifest['assets'] = [first[a['mode']] if a['chapter'] == 1 else a for a in manifest['assets']]
        (stage/'app'/path.name).write_text(json.dumps(catalog))
    ext = stage/'tls.ext'
    ext.write_text('subjectAltName=IP:127.0.0.1\n'
                   'basicConstraints=critical,CA:FALSE\n'
                   'keyUsage=critical,digitalSignature,keyEncipherment\n'
                   'extendedKeyUsage=serverAuth\nsubjectKeyIdentifier=hash\nauthorityKeyIdentifier=keyid\n')
    ca, key, csr, cert = [stage/name for name in ('ca.crt', 'tls.key', 'tls.csr', 'tls.crt')]
    ca_key = stage/'ca.key'
    quiet = {'stdout': subprocess.DEVNULL, 'stderr': subprocess.DEVNULL}
    threads = []
    try:
        call('openssl', 'req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-sha256', '-days', '1',
             '-subj', '/CN=Chang Dao Private Simulator CA', '-keyout', ca_key, '-out', ca,
             '-addext', 'basicConstraints=critical,CA:TRUE,pathlen:0',
             '-addext', 'keyUsage=critical,keyCertSign,cRLSign', '-addext', 'subjectKeyIdentifier=hash', **quiet)
        call('openssl', 'req', '-newkey', 'rsa:2048', '-nodes', '-subj', '/CN=127.0.0.1',
             '-keyout', key, '-out', csr, **quiet)
        call('openssl', 'x509', '-req', '-in', csr, '-CA', ca, '-CAkey', ca_key, '-CAcreateserial',
             '-out', cert, '-days', '1', '-sha256', '-extfile', ext, **quiet)
        # Fail before building or trusting a malformed test chain, not after the UI run.
        call('openssl', 'verify', '-x509_strict', '-purpose', 'sslserver', '-verify_ip', '127.0.0.1',
             '-CAfile', ca, cert, **quiet)
        call('xcrun', 'simctl', 'keychain', args.device, 'add-root-cert', ca)
        tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        tls.load_cert_chain(cert, key)
        wire.socket = tls.wrap_socket(wire.socket, server_side=True)
        for server in (wire, control):
            thread = Thread(target=server.serve_forever, daemon=True)
            thread.start()
            threads.append((thread, server))
        env = {k: v for k, v in os.environ.items() if k not in ('TUIST_CHANGDAO_RELEASE_STAGE', 'TUIST_CHANGDAO_LISTENING_QA_STAGE')}
        dest = f'id={args.device}'
        with (stage/'build.log').open('wb') as log:
            call('mise', 'exec', '--', 'tuist', 'generate', '--no-open',
                 env={**env, 'TUIST_CHANGDAO_RELEASE_STAGE': stage.name, 'TUIST_CHANGDAO_RELEASE_SCOPE': scope},
                 stdout=log, stderr=subprocess.STDOUT)
            call('xcodebuild', 'build-for-testing', '-workspace', 'iOSInfra.xcworkspace', '-scheme', 'DaodejingReader', '-configuration', 'Debug',
                 '-destination', dest, '-derivedDataPath', args.derived, 'CODE_SIGNING_ALLOWED=NO', stdout=log, stderr=subprocess.STDOUT)
        products = args.derived/'Build/Products'
        source_run = max(products.glob('DaodejingReader_iphonesimulator*.xctestrun'), key=lambda p: p.stat().st_mtime)
        config = plistlib.loads(source_run.read_bytes())
        targets = ([x for c in config['TestConfigurations'] for x in c['TestTargets']]
                   if 'TestConfigurations' in config else config.values())
        (target,) = [x for x in targets if isinstance(x, dict) and x.get('BlueprintName') == 'DaodejingReaderUITests']
        target_app = Path(target['UITargetAppPath'].replace('__TESTROOT__', str(products.resolve())))
        if not target_app.resolve(strict=True).is_relative_to(products.resolve(strict=True)):
            raise ValueError('The test target is not the isolated outage app')
        read_shipped_english(target_app/CONTENT/'chapters-en.json')
        if args.locale == 'fr-FR':
            if {p.name for p in target_app.glob('narration-catalog-*.json')} != {'narration-catalog-fr-FR.json'} \
                    or {p.name for p in (target_app/CONTENT).glob('chapters-*.json')} != {'chapters-en.json', 'chapters-fr-FR.json'}:
                raise ValueError('French fixture binary leaked other editions')
        target.setdefault('EnvironmentVariables', {})['CHANGDAO_PRIVATE_QA_OUTAGE_CONTROL'] = f'http://127.0.0.1:{control.server_port}/offline'
        xctestrun = products/(stage.name+'.xctestrun')
        with xctestrun.open('xb') as output:
            plistlib.dump(config, output)
        with (stage/'test.log').open('wb') as log:
            call('xcodebuild', 'test-without-building', '-xctestrun', xctestrun, '-destination', dest,
                 '-parallel-testing-enabled', 'NO', '-collect-test-diagnostics', 'never', '-resultBundlePath', stage/'offline.xcresult',
                 f'-only-testing:DaodejingReaderUITests/PrivateNarrationQAUITests/{test_name}',
                 stdout=log, stderr=subprocess.STDOUT)
        if not offline.is_set() or set(bodies) != {e.get('path') for e in events if e.get('status') == 206} \
                or any(e.get('afterOffline') for e in events):
            raise ValueError('Expected complete online media fetch and no app requests after the outage')
        request = Request(endpoint+next(iter(bodies)), headers={'Range': 'bytes=0-0'})
        direct = build_opener(ProxyHandler({}), HTTPSHandler(context=ssl.create_default_context(cafile=str(ca))))
        try:
            with direct.open(request, timeout=5):
                raise ValueError('Fixture still served media after outage')
        except HTTPError as failure:
            if failure.code != 503:
                raise
            events[-1]['probe'] = 'host-negative-control'
        print('Verified both modes without any app media request after origin outage; host negative control returned HTTP 503')
    finally:
        for thread, server in threads:
            server.shutdown()
            server.server_close()
            thread.join(timeout=2)
        (stage/'wire.json').write_text(json.dumps(events, indent=2))
        for path in (ca_key, key):
            path.unlink(missing_ok=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ('stage', 'evidence'):
        parser.add_argument('--'+field, required=True, type=Path)
    for field in ('output', 'derived', 'catalog-template'):
        parser.add_argument('--'+field, type=Path)
    parser.add_argument('--device', help='Fresh, dedicated simulator identifier')
    parser.add_argument('--locale', choices=tuple(REPLAY_SCOPES), default='de-DE')
    parser.add_argument('--verify-only', action='store_true', help='Read pinned media without using Xcode or network')
    args = parser.parse_args()
    if args.verify_only:
        print(json.dumps(verify_replay_media(args.stage, args.evidence, args.locale)[2], indent=2))
    elif not all((args.output, args.derived, args.catalog_template, args.device)):
        parser.error('--output, --derived, --catalog-template and --device are required to run the simulator')
    else:
        run(args)
