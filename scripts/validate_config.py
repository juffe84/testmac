#!/usr/bin/env python3
"""Validate settings without printing any secret values."""
import os
import sys


def errors(env):
    result = []
    for key in ('TS_OAUTH_CLIENT_ID', 'TS_OAUTH_SECRET', 'MACOS_PASSWORD', 'VNC_PASSWORD'):
        if not env.get(key):
            result.append(f'Missing GitHub Actions secret: {key}')
    password = env.get('MACOS_PASSWORD', '')
    if password and (len(password) < 16 or any(c in password for c in '\r\n\0')):
        result.append('MACOS_PASSWORD must contain at least 16 characters, without line breaks/NUL.')
    password = env.get('VNC_PASSWORD', '')
    if password and (len(password) != 8 or not password.isascii() or not all(33 <= ord(c) <= 126 for c in password)):
        result.append('VNC_PASSWORD must contain exactly 8 printable ASCII characters without spaces (legacy VNC limit).')
    if env.get('SESSION_MINUTES') not in ('30', '60', '120', '240'):
        result.append('SESSION_MINUTES must be 30, 60, 120 or 240.')
    return result


if __name__ == '__main__':
    problems = errors(os.environ)
    for problem in problems:
        print(f'::error::{problem}', file=sys.stderr)
    if problems:
        sys.exit(1)
    print('Required secrets and session duration are valid; no secret values were printed.')
