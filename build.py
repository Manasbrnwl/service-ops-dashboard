"""Netlify build step: fetch and normalize the dataset with the same code the local server uses.

Writes netlify/data/usage.json, which the /api function bundles. Fails the build (and so
leaves the previous deploy live) if the dataset cannot be fetched or comes back empty.
"""
import json
from pathlib import Path

from app import load_data

OUT = Path(__file__).parent / 'netlify' / 'data' / 'usage.json'


def main():
    rows = load_data()
    if not rows:
        raise SystemExit('Dataset is empty after normalization; refusing to deploy.')
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(rows), encoding='utf-8')
    print(f'Wrote {len(rows)} normalized rows to {OUT}', flush=True)


if __name__ == '__main__':
    main()
