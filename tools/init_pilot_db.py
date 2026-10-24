"""Create a NEW isolated pilot database. Refuses existing paths."""
import argparse
from pathlib import Path
from receiver.enrollment import init_enrollment_test_db

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--path',type=Path,required=True)
    args=parser.parse_args()
    path=args.path.expanduser().resolve()
    if path.exists():
        raise SystemExit('Refusing an existing database path; choose a new pilot-only file.')
    path.parent.mkdir(parents=True,exist_ok=True)
    try:
        init_enrollment_test_db(path)
    except FileExistsError:
        raise SystemExit('Database path already exists; no changes made.') from None
    print('Created empty isolated pilot schema:',path)

if __name__=='__main__':
    main()
