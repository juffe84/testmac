#!/usr/bin/env python3
"""Provision the Apple remote-desktop agents on an ephemeral hosted CI Mac.

This uses the runner image's existing Full Disk Access. It grants only the
screen/input services needed by Apple's agent; it never disables TCC or SIP.
The internal schema is checked and changes fail explicitly if unsupported.
"""
import os
import pathlib
import sqlite3
import sys
import time

AGENTS = ('com.apple.screensharing.agent', 'com.apple.RemoteDesktop.agent')
SERVICES = ('kTCCServiceScreenCapture', 'kTCCServiceAccessibility', 'kTCCServicePostEvent')


def configure(path):
    if not path.is_file():
        raise RuntimeError('The macOS system TCC database was not found.')
    with sqlite3.connect(f'file:{path}?mode=rw', uri=True, timeout=15) as db:
        columns = {row[1] for row in db.execute('PRAGMA table_info(access)')}
        required = {'service', 'client', 'client_type', 'auth_value', 'auth_reason', 'auth_version',
                    'indirect_object_identifier', 'flags', 'last_modified'}
        if not required <= columns:
            raise RuntimeError('Unsupported macOS TCC schema; desktop permissions were not changed.')
        names = sorted(required)
        query = ('INSERT OR REPLACE INTO access (' + ','.join(names) + ') VALUES ('
                 + ','.join('?' for _ in names) + ')')
        for agent in AGENTS:
            for service in SERVICES:
                values = dict(service=service, client=agent, client_type=0, auth_value=2,
                              auth_reason=4, auth_version=1, indirect_object_identifier='UNUSED',
                              flags=0, last_modified=int(time.time()))
                db.execute(query, [values[name] for name in names])


if __name__ == '__main__':
    if (sys.platform != 'darwin' or os.geteuid() != 0
            or os.environ.get('GITHUB_ACTIONS') != 'true'
            or os.environ.get('RUNNER_ENVIRONMENT') != 'github-hosted'):
        sys.exit('This helper is restricted to root on a fresh GitHub-hosted macOS runner.')
    try:
        configure(pathlib.Path('/Library/Application Support/com.apple.TCC/TCC.db'))
    except (RuntimeError, sqlite3.Error) as exc:
        sys.exit(f'Cannot provision remote-desktop privacy permissions: {exc}')
    print('Specific Apple screen-sharing agent permissions provisioned for this disposable runner.')
