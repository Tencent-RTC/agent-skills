"""Start two or three loopback-only Vite test clients and stop them together."""
import argparse
import os
from pathlib import Path
import signal
import subprocess
import time

from web_probe import manifest


def start(root, group):
    vite = root / 'node_modules/vite/bin/vite.js'
    if not vite.is_file() or manifest(root / 'package.json').get('scripts', {}).get('dev') != 'vite':
        raise SystemExit("Expected a local Vite install and a plain vite dev script. Use the project's own launcher.")
    if not (root / 'call-test-plugin.mjs').is_file():
        raise SystemExit('Configure the local identity plugin first.')
    children = []
    try:
        for port, role in enumerate('ABC' if group else 'AB', 5173):
            children.append(subprocess.Popen(
                ['node', str(vite), '--host', '127.0.0.1', '--strictPort', '--port', str(port)],
                cwd=root, env={**os.environ, 'CALL_ROLE': role}))
        while all(child.poll() is None for child in children):
            time.sleep(0.3)
        raise SystemExit('A client stopped. Check the Vite output and port availability.')
    except KeyboardInterrupt:
        pass
    finally:
        for child in children:
            if child.poll() is None:
                child.terminate()
        for child in children:
            try:
                child.wait(timeout=4)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait()


if __name__ == '__main__':
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument('app', type=Path)
    args.add_argument('--group', action='store_true')
    opts = args.parse_args()
    signal.signal(signal.SIGTERM, signal.default_int_handler)
    start(opts.app.resolve(), opts.group)
