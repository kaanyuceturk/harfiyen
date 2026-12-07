#!/usr/bin/env python3
"""Builds a macOS Quick Action (Services menu entry) that restores Turkish letters in the selected text of any app.

    python3 extras/macos/make_quick_action.py <output folder>

writes <output folder>/harfiyen.workflow. To use it, put that bundle into ~/Library/Services (or double-click it and
choose Install), then give it a key in System Settings > Keyboard > Keyboard Shortcuts > Services > Text.

The action runs the harfiyen package of THIS checkout with the system Python (/usr/bin/python3), so the bundle holds
the checkout's path: build it again after moving or renaming the folder. Standard library only.
"""
import os
import plistlib
import sys
import uuid

NAME = 'harfiyen'
MENU_TITLE = 'harfiyen: Türkçe harfleri düzelt'


def command(package_dir):
    quoted = "'" + package_dir.replace("'", "'\\''") + "'"
    return 'PYTHONIOENCODING=utf-8 PYTHONPATH=%s /usr/bin/python3 -m harfiyen' % quoted


def document(package_dir):
    def arg(i, name, default):
        return {'default value': default, 'name': name, 'required': '0', 'type': '0', 'uuid': str(i)}
    text = {'Container': 'List', 'Types': ['com.apple.cocoa.string']}
    action = {
        'AMAccepts': dict(text, Optional=True),
        'AMActionVersion': '2.0.3',
        'AMApplication': ['Automator'],
        'AMParameterProperties': {k: {} for k in ('COMMAND_STRING', 'CheckedForUserDefaultShell', 'inputMethod', 'shell', 'source')},
        'AMProvides': text,
        'ActionBundlePath': '/System/Library/Automator/Run Shell Script.action',
        'ActionName': 'Run Shell Script',
        'ActionParameters': {
            'COMMAND_STRING': command(package_dir),
            'CheckedForUserDefaultShell': True,
            'inputMethod': 0,            # 0: the selected text arrives on standard input
            'shell': '/bin/zsh',
            'source': '',
        },
        'BundleIdentifier': 'com.apple.RunShellScript',
        'CFBundleVersion': '2.0.3',
        'CanShowSelectedItemsWhenRun': False,
        'CanShowWhenRun': True,
        'Category': ['AMCategoryUtilities'],
        'Class Name': 'RunShellScriptAction',
        'InputUUID': str(uuid.uuid4()).upper(),
        'Keywords': ['Shell', 'Script', 'Command', 'Run', 'Unix'],
        'OutputUUID': str(uuid.uuid4()).upper(),
        'UUID': str(uuid.uuid4()).upper(),
        'UnlocalizedApplications': ['Automator'],
        'arguments': {
            '0': arg(0, 'inputMethod', 0),
            '1': arg(1, 'CheckedForUserDefaultShell', False),
            '2': arg(2, 'source', ''),
            '3': arg(3, 'COMMAND_STRING', ''),
            '4': arg(4, 'shell', '/bin/sh'),
        },
        'conversionLabel': 0,
        'isViewVisible': 1,
        'location': '309.000000:305.000000',
        'nibPath': '/System/Library/Automator/Run Shell Script.action/Contents/Resources/Base.lproj/main.nib',
    }
    return {
        'AMApplicationBuild': '534',
        'AMApplicationVersion': '2.10',
        'AMDocumentVersion': '2',
        'actions': [{'action': action, 'isViewVisible': 1}],
        'connectors': {},
        'workflowMetaData': {
            'applicationBundleIDsByPath': {},
            'applicationPaths': [],
            'inputTypeIdentifier': 'com.apple.Automator.text',
            'outputTypeIdentifier': 'com.apple.Automator.text',     # the result replaces the selected text
            'presentationMode': 15,
            'processesInput': False,
            'serviceInputTypeIdentifier': 'com.apple.Automator.text',
            'serviceOutputTypeIdentifier': 'com.apple.Automator.text',
            'serviceProcessesInput': False,
            'systemImageName': 'NSActionTemplate',
            'useAutomaticInputType': False,
            'workflowTypeIdentifier': 'com.apple.Automator.servicesMenu',
        },
    }


def info():
    return {'NSServices': [{
        'NSBackgroundColorName': 'background',
        'NSIconName': 'NSActionTemplate',
        'NSMenuItem': {'default': MENU_TITLE},
        'NSMessage': 'runWorkflowAsService',
        'NSSendTypes': ['public.utf8-plain-text'],
        'NSReturnTypes': ['public.utf8-plain-text'],
    }]}


def main(argv):
    if len(argv) != 2:
        sys.exit(__doc__)
    here = os.path.dirname(os.path.abspath(__file__))
    package_dir = os.path.normpath(os.path.join(here, '..', '..', 'python'))
    if not os.path.isfile(os.path.join(package_dir, 'harfiyen', 'core.py')):
        sys.exit('harfiyen package not found next to this script: ' + package_dir)
    contents = os.path.join(os.path.abspath(argv[1]), NAME + '.workflow', 'Contents')
    os.makedirs(contents, exist_ok=True)
    with open(os.path.join(contents, 'document.wflow'), 'wb') as f:
        plistlib.dump(document(package_dir), f)
    with open(os.path.join(contents, 'Info.plist'), 'wb') as f:
        plistlib.dump(info(), f)
    print(os.path.dirname(contents))


if __name__ == '__main__':
    main(sys.argv)
