"""Create only the new OAuth staging-v2 database; refuse existing or linked paths."""

from pathlib import Path

from receiver.enrollment import init_enrollment_test_db


TARGET = Path('/var/lib/wlt-oauth-staging-v2/staging.db')


def initialize(path=TARGET):
    path = Path(path)
    parent = path.parent
    if path.exists() or path.is_symlink():
        raise FileExistsError('Refusing an existing database path')
    if not parent.is_dir() or parent.is_symlink():
        raise ValueError('Database parent must be an existing real directory')
    resolved_parent = parent.resolve(strict=True)
    if path == TARGET and resolved_parent != TARGET.parent:
        raise ValueError('Staging-v2 data directory must not be redirected')
    init_enrollment_test_db(path)
    return path


def main():
    try:
        path = initialize()
    except (FileExistsError, OSError, ValueError) as error:
        raise SystemExit(f'Staging-v2 database initialization refused: {error}') from None
    print('Created empty isolated staging-v2 schema:', path)


if __name__ == '__main__':
    main()
