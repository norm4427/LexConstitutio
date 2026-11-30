"""Runs courtlistener.py cites, then summaries (each stops cleanly when the day's request quota is gone). Rerun daily."""
import subprocess, sys
for m in ('cites', 'summaries'):
    print('==', m, flush=True)
    subprocess.run([sys.executable, '-u', 'scripts/courtlistener.py', m])
