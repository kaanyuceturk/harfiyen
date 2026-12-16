#!/usr/bin/env python3
"""Builds harfiyen.service: restores Turkish letters in the selected text of any Mac app.

    python3 extras/macos/make_service.py <output folder> [--title TEXT] [--name NAME]

As a Services menu entry it gets the selection from the app and keeps the formatting (fonts, bold, lists, pictures);
give it a key in System Settings > Keyboard > Keyboard Shortcuts > Services > Text. Some apps (WhatsApp, Messages: Mac
Catalyst apps) show no Services at all; for those start the program with --stay:

    open -a ~/Library/Services/harfiyen.service --args --stay

It then stays running and listens for ⌃⌥⌘- in every app: copies the selection, restores it, pastes, puts the old
clipboard back. Without a selection it takes the paragraph left of the cursor, i.e. what was just typed. To have de/da and
the apostrophe after names put right too, in both ways of use:

    defaults write io.github.kaanyuceturk.harfiyen tidy -bool true

With --stay there is also a sign in the menu bar (ğ), an automatic mode per app and the right ⌥ key (service/auto.swift).
The key needs the Accessibility permission (System Settings > Privacy & Security > Accessibility; on
macOS 27 under Device Control and Data Access), again after every new build: the permission belongs to the build.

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


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('folder')
    ap.add_argument('--title', default=TITLE, help='the Services menu entry that keeps the formatting')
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
        'LSUIElement': True,
        'LSMinimumSystemVersion': '11.0',
        'HarfiyenPortName': a.name,
        'NSServices': [{
            'NSMenuItem': {'default': a.title},
            'NSMessage': 'restore',
            'NSPortName': a.name,
            'NSSendTypes': rich + plain,
            'NSReturnTypes': rich + plain,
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
