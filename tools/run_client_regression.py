"""Full regression with a machine-readable result; optional trusted Lua runtime."""
import argparse
import io
import json
import os
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--lua', type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    if args.lua:
        os.environ['WLT_TEST_LUA'] = str(args.lua.resolve(strict=True))
    sys.path.insert(0, str(ROOT))
    os.chdir(ROOT)
    suite = unittest.defaultTestLoader.discover(str(ROOT / 'tests'))
    with (args.output / 'regression.log').open('w', encoding='utf-8') as log:
        result = unittest.TextTestRunner(stream=log, verbosity=2).run(suite)
    data = {'tests': result.testsRun, 'passed': result.testsRun - len(result.skipped) - len(result.failures) - len(result.errors),
            'failures': len(result.failures), 'errors': len(result.errors), 'skipped': len(result.skipped),
            'skip_reasons': [(str(test), reason) for test, reason in result.skipped], 'python': sys.version}
    (args.output / 'results.json').write_text(json.dumps(data, indent=2), encoding='utf-8')
    print(json.dumps(data, indent=2))
    return 0 if result.wasSuccessful() else 1


if __name__ == '__main__':
    raise SystemExit(main())
