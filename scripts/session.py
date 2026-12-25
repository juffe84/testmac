#!/usr/bin/env python3
"""Bound the manual integration-test window; do not auto-restart the runner."""
import os
import time


def duration(value):
    if value not in ('30', '60', '120', '240'):
        raise ValueError('Session length must be 30, 60, 120 or 240 minutes.')
    return int(value) * 60


if __name__ == '__main__':
    end = time.monotonic() + duration(os.environ.get('SESSION_MINUTES', ''))
    while True:
        remaining = end - time.monotonic()
        if remaining <= 0:
            break
        print(f'Graphical test session: {int(remaining // 60) + 1} minute(s) remaining. Cancel workflow to finish.', flush=True)
        time.sleep(min(60, remaining))
    print('Session expired. Closing desktop.')
