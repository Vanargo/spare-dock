"""Local command line for SD-01. Run python -m spare_dock --help."""
import os
for key in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','BLIS_NUM_THREADS'):
    os.environ[key] = '1'

import argparse
import platform
import shutil
import sys
import time
from pathlib import Path
import psutil
from source import check, save, require, read, sha, ROOT, REG


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices='check prepare fit choose seal evaluate verify export'.split())
    parser.add_argument('out', type=Path, help='New directory')
    parser.add_argument('--data', type=Path, default=Path('data'))
    parser.add_argument('--source', type=Path, default=Path('runs/input'))
    parser.add_argument('--prepared', type=Path, default=Path('runs/grid'))
    parser.add_argument('--models', type=Path)
    parser.add_argument('--choices', type=Path)
    parser.add_argument('--sealed', type=Path)
    parser.add_argument('--results', type=Path)
    parser.add_argument('--verified', type=Path)
    parser.add_argument('--date')
    parser.add_argument('--final', action='store_true', help='Sep-Dec. Default is Jul-Aug only.')
    args = parser.parse_args()
    action, out = args.action, args.out
    if out.exists():
        parser.error('Output exists. Choose a new directory.')
    start = time.monotonic()
    free = psutil.virtual_memory().available
    disk = shutil.disk_usage(out.resolve().anchor).free
    if free < 1*2**30 or disk < 3*2**30:
        print('Insufficient memory or disk space', file=sys.stderr)
        return 4
    try:
        if action == 'check':
            check(args.data, out)
        else:
            out.mkdir(parents=True)
            (out/'INCOMPLETE').touch()
            if action == 'prepare':
                from prepare import prepare
                prepare(args.source, out)
            else:
                from workflow import run
                run(args)
        mem = psutil.Process().memory_info()
        stats = dict(action=action, python=platform.python_version(), system=platform.system(),
                     free_before=free, disk_before=disk, seconds=round(time.monotonic()-start,3),
                     peak_bytes=getattr(mem,'peak_wset',None),
                     bytes=sum(p.stat().st_size for p in out.rglob('*') if p.is_file()))
        save(out/'resources.json', stats)
        print(stats, flush=True)
        if (stats['peak_bytes'] or 0) > 3*2**30 or stats['bytes'] > 12*2**30:
            (out/'INCOMPLETE').touch()
            raise RuntimeError('Resource limit exceeded')
        (out/'INCOMPLETE').unlink(missing_ok=True)
    except (ValueError, RuntimeError, OSError, ArithmeticError, MemoryError) as e:
        print(f'{action}: {e}. Check inputs and retry in a fresh directory.', file=sys.stderr)
        return 3 if isinstance(e, ValueError) else 4
    return 0


if __name__ == '__main__':
    sys.exit(main())
