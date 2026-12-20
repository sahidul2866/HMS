#!/usr/bin/python3
"""Root-owned forced SSH command: only deploy the current save_on commit."""
import fcntl
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
import urllib.request
from datetime import datetime, timezone

BASE = Path('/opt/saveon')
REPOSITORY = 'sahidul2866/HMS'


def run(args, **kwargs):
    return subprocess.run(args, check=True, **kwargs)


def compose(release, *args, background=False, **kwargs):
    env = os.environ.copy()
    env['RELEASE_SHA'] = release.name
    command = ['docker', 'compose', '--project-name', 'saveon-production', '--env-file', str(BASE/'production.env'), '-f', str(release/'deployment/digitalocean/compose.production.yml'), *args]
    return subprocess.Popen(command, env=env, **kwargs) if background else run(command, env=env, **kwargs)


def deploy(sha):
    request = urllib.request.Request(f'https://api.github.com/repos/{REPOSITORY}/git/ref/heads/save_on', headers={'User-Agent':'SAVEON-release-controller'})
    with urllib.request.urlopen(request, timeout=30) as response:
        head = json.load(response)['object']['sha']
    if sha != head:
        raise RuntimeError('Only the current save_on head can be deployed; refusing obsolete/unapproved ref')
    with tempfile.TemporaryDirectory(dir=BASE, prefix='incoming-') as staging:
        staging = Path(staging)
        bundle = staging/'images.tar.gz'
        remaining = 800*1024*1024
        with bundle.open('wb') as output:
            while chunk := sys.stdin.buffer.read(min(1024*1024, remaining+1)):
                remaining -= len(chunk)
                if remaining < 0:
                    raise RuntimeError('Image bundle exceeds 800 MiB limit')
                output.write(chunk)
        run(['docker','load','--input',str(bundle)])
        for name in ['saveon-api','saveon-web']:
            run(['docker','image','inspect',f'{name}:{sha}'], stdout=subprocess.DEVNULL)
        archive = staging/'source.tar.gz'
        with urllib.request.urlopen(f'https://codeload.github.com/{REPOSITORY}/tar.gz/{sha}',timeout=60) as response, archive.open('wb') as output:
            shutil.copyfileobj(response, output)
        with tarfile.open(archive) as source:
            source.extractall(staging/'source', filter='data')
        extracted = next((staging/'source').iterdir())
        release = BASE/'releases'/sha
        if not release.exists():
            shutil.move(str(extracted), release)
        current = BASE/'current'
        previous = current.resolve() if current.exists() else None
        compose(release, 'config', '--quiet')
        compose(release, 'pull', 'db', 'gateway')
        if previous:
            stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
            backup = BASE/'backups'/f'before-{stamp}-{sha[:12]}.dump.age'
            partial = backup.with_suffix('.partial')
            producer = compose(previous,'exec','-T','db','pg_dump','-U','saveon','-d','saveon','-Fc',stdout=subprocess.PIPE,background=True)
            try:
                with partial.open('xb') as output:
                    run(['age','--recipients-file',str(BASE/'backup-recipient.txt')],stdin=producer.stdout,stdout=output)
                producer.stdout.close()
                if producer.wait() != 0: raise RuntimeError('Database backup failed; deployment aborted')
                partial.replace(backup)
            finally:
                if producer.poll() is None: producer.kill(); producer.wait()
                partial.unlink(missing_ok=True)
        try:
            compose(release,'up','-d','--wait','--wait-timeout','300','--remove-orphans')
            for attempt in range(60):
                try:
                    # Wait for initial ACME issuance without bypassing certificate validation.
                    with urllib.request.urlopen('https://134.209.153.44/health/live',timeout=10) as response:
                        if response.status != 200: raise RuntimeError('Public HTTPS health check failed')
                    break
                except Exception:
                    if attempt == 59: raise
                    time.sleep(5)
        except Exception:
            if previous:
                print('Release failed; attempting prior application images. Database backup retained; no automatic database downgrade.',flush=True)
                compose(previous,'up','-d','--wait','--wait-timeout','300')
            raise
        temporary = BASE/'current.new'
        temporary.unlink(missing_ok=True)
        temporary.symlink_to(release)
        temporary.replace(current)
        (BASE/'release.json').write_text(json.dumps({'commit':sha,'deployed_at':datetime.now(timezone.utc).isoformat(),'previous':previous.name if previous else None}))
        print(f'Deployed {sha}',flush=True)


def main():
    os.umask(0o077)
    command = os.environ.get('SSH_ORIGINAL_COMMAND','')
    match = re.fullmatch(r'deploy ([0-9a-f]{40})',command)
    if not match:
        sys.exit('Only deploy <40-character SHA> is permitted; shell, forwarding and file access are disabled')
    with (BASE/'deployment.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        deploy(match.group(1))


if __name__ == '__main__':
    main()
