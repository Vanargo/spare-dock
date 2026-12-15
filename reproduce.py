"""Run SD-01 in a fresh directory, stopping on any failed command."""
import argparse
from pathlib import Path
import subprocess
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=Path('runs/reproduction'))
    parser.add_argument('--data',type=Path,default=Path('data'))
    parser.add_argument('--stop',choices=['prepare','dev','seal','all'],default='all')
    parser.add_argument('--resume',choices=['dev','final','evaluate'])
    args = parser.parse_args()
    root = args.root
    base = ['--data',args.data,'--source',root/'input','--prepared',root/'grid']
    def execute(op,dest,flags):
        print('Running',op,dest,flush=True)
        subprocess.run([sys.executable,'-m','spare_dock',op,dest,*flags],check=True)
    if not args.resume:
        subprocess.run([sys.executable,'-m','unittest','-v'],check=True)
        execute('check',root/'input',base)
        execute('prepare',root/'grid',base)
        if args.stop=='prepare':
            return
    for stage in ('dev','final'):
        if stage=='dev' and args.resume in ('final','evaluate'):
            continue
        flags = base + (['--final'] if stage=='final' else [])
        for op,folder in [('fit','models'),('choose','choices'),('seal','sealed'),
                          ('evaluate','results'),('verify','verified'),('export','viewer')]:
            dest = root/stage/folder
            if args.resume!='evaluate' or op not in ('fit','choose','seal'):
                execute(op,dest,flags)
            if stage=='final' and op=='seal' and args.stop=='seal':
                return
            flags = flags + ['--'+folder,dest]
        if stage=='dev' and args.stop=='dev':
            return


if __name__ == '__main__':
    main()
