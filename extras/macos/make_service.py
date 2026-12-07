#!/usr/bin/env python3
"""Builds harfiyen.service: two macOS Services menu entries that restore Turkish letters in the selected text.

    python3 extras/macos/make_service.py <output folder> [--title TEXT] [--title-anywhere TEXT] [--name NAME]

The first entry gets the selection from the app and keeps the formatting (fonts, bold, lists, pictures); it shows up
where the app offers its selection to Services. The second is in the Services menu of every app: it copies and pastes
by keyboard, for apps that offer nothing (WhatsApp, Messages ...), and needs to be switched on once in
System Settings > Privacy & Security > Accessibility (macOS 27: under Device Control and Data Access; again after every
new build: the permission belongs to the build). `open "x-apple.systempreferences:com.apple.settings.PrivacySecurity.extension?Privacy_Accessibility"`
opens that page directly.

To use it, build into ~/Library/Services, then give the entries a key in
System Settings > Keyboard > Keyboard Shortcuts > Services (Text / General).

Needs the Swift compiler of the Xcode Command Line Tools (swiftc). The bundle carries its own copy of the two JS files
of this checkout and does not point back at it: build again after the engine or its data changes. Standard library only.
"""
import argparse
import glob
import os
import plistlib
import shutil
import subprocess
import sys

TITLE = 'harfiyen: Türkçe harfleri düzelt'
TITLE_ANYWHERE = 'harfiyen: her uygulamada düzelt (kopyala-yapıştır)'


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('folder')
    ap.add_argument('--title', default=TITLE, help='the Services menu entry that keeps the formatting')
    ap.add_argument('--title-anywhere', default=TITLE_ANYWHERE, help='the Services menu entry that copies and pastes')
    ap.add_argument('--name', default='harfiyen', help='bundle name; a second copy under another name can be tried beside the first')
    a = ap.parse_args(argv[1:])
    here = os.path.dirname(os.path.abspath(__file__))
    js = os.path.normpath(os.path.join(here, '..', '..', 'js'))
    for f in ('harfiyen.js', 'harfiyen-data.js'):
        if not os.path.isfile(os.path.join(js, f)):
            sys.exit('engine file not found: ' + os.path.join(js, f))
    with open(os.path.join(js, 'package.json'), encoding='utf-8') as f:
        import json
        version = json.load(f)['version']
    bundle = os.path.join(os.path.abspath(a.folder), a.name + '.service')
    contents = os.path.join(bundle, 'Contents')
    if os.path.isdir(contents):
        shutil.rmtree(contents)          # our own earlier build
    os.makedirs(os.path.join(contents, 'MacOS'))
    os.makedirs(os.path.join(contents, 'Resources'))
    for f in ('harfiyen.js', 'harfiyen-data.js'):
        shutil.copyfile(os.path.join(js, f), os.path.join(contents, 'Resources', f))
    rich, plain = ['com.apple.flat-rtfd', 'public.rtf', 'NSRTFDPboardType', 'NSRTFPboardType'], ['public.utf8-plain-text', 'NSStringPboardType']
    info = {
        'CFBundleExecutable': 'harfiyen',
        'CFBundleIdentifier': 'io.github.kaanyuceturk.' + a.name,
        'CFBundleName': a.name,
        'CFBundlePackageType': 'APPL',
        'CFBundleShortVersionString': version,
        'CFBundleVersion': version,
        'LSBackgroundOnly': True,
        'LSMinimumSystemVersion': '11.0',
        'HarfiyenPortName': a.name,
        'NSServices': [{
            'NSMenuItem': {'default': a.title},
            'NSMessage': 'restore',
            'NSPortName': a.name,
            'NSSendTypes': rich + plain,
            'NSReturnTypes': rich + plain,
        }, {
            'NSMenuItem': {'default': a.title_anywhere},        # no send or return types: offered everywhere
            'NSMessage': 'restoreSelection',
            'NSPortName': a.name,
        }],
    }
    with open(os.path.join(contents, 'Info.plist'), 'wb') as f:
        plistlib.dump(info, f)
    exe = os.path.join(contents, 'MacOS', 'harfiyen')
    subprocess.run(['swiftc', '-O'] + sorted(glob.glob(os.path.join(here, 'service', '*.swift'))) + ['-o', exe], check=True)
    subprocess.run(['codesign', '--force', '--sign', '-', bundle], check=True)     # ad-hoc: no certificate, no keychain
    print(bundle)


if __name__ == '__main__':
    main(sys.argv)
