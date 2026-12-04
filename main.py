#!/usr/bin/env python3
"""Competition entrypoint: write deterministic front page to /output/entry.png."""
import os
import shutil


def main():
    src = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets', 'entry.png')
    out_dir = '/output'
    out_path = os.path.join(out_dir, 'entry.png')
    os.makedirs(out_dir, exist_ok=True)
    shutil.copyfile(src, out_path)


if __name__ == '__main__':
    main()
