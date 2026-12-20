#!/usr/bin/python3
"""Daily local backup; off-Droplet replication must be configured separately."""
from datetime import datetime, timezone
import fcntl
import os
from pathlib import Path
import subprocess

BASE=Path('/opt/saveon')


def main():
    os.umask(0o077)
    with (BASE/'deployment.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        release=(BASE/'current').resolve(strict=True)
        env=os.environ.copy();env['RELEASE_SHA']=release.name
        destination=BASE/'backups'/('daily-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'.dump.age')
        partial=destination.with_suffix('.partial')
        try:
            with partial.open('xb') as output:
                producer=subprocess.Popen(['docker','compose','--project-name','saveon-production','--env-file',str(BASE/'production.env'),'-f',str(release/'deployment/digitalocean/compose.production.yml'),'exec','-T','db','pg_dump','-U','saveon','-d','saveon','-Fc'],env=env,stdout=subprocess.PIPE)
                try:
                    subprocess.run(['/usr/local/bin/age','--recipients-file',str(BASE/'backup-recipient.txt')],stdin=producer.stdout,stdout=output,check=True)
                    producer.stdout.close()
                    if producer.wait() != 0: raise RuntimeError('Database dump failed')
                finally:
                    if producer.poll() is None: producer.kill(); producer.wait()
            partial.replace(destination)
        finally:
            partial.unlink(missing_ok=True)
        # Retain fourteen daily restore points. Before-release backups are preserved.
        for old in sorted((BASE/'backups').glob('daily-*.dump.age'),reverse=True)[14:]:old.unlink()
        print(destination.name)


if __name__=='__main__':main()
