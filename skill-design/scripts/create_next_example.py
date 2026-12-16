"""Generate an isolated Next.js example from the skill. Does not install dependencies."""
import argparse
import json
from pathlib import Path
import shutil


# Version pins are reproducible examples, not a claim of latest releases.
PACKAGE = {
    'name': 'skill-design-next-example',
    'version': '1.0.0',
    'private': True,
    'scripts': {
        'dev': 'next dev --hostname 127.0.0.1',
        'build': 'next build',
        'start': 'next start --hostname 127.0.0.1',
        'typecheck': 'tsc --noEmit',
    },
    'dependencies': {'next': '16.4.6', 'react': '19.3.1', 'react-dom': '19.3.1'},
    'devDependencies': {
        'typescript': '5.9.3',
        '@types/react': '^19.2.0',
        '@types/react-dom': '^19.2.0',
        '@types/node': '^22.0.0',
    },
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    root = parser.parse_args().output.resolve()
    if root.exists() and (not root.is_dir() or any(root.iterdir())):
        parser.error('Output must be absent or empty')

    source = Path(__file__).resolve().parents[1]
    (root / 'app').mkdir(parents=True)
    (root / 'public').mkdir()
    shutil.copy2(source / 'LICENSE', root / 'LICENSE')
    for name in ('tokens.css', 'appearance-presets.css'):
        shutil.copy2(source / 'assets' / name, root / 'public' / name)
    for name in ('layout.tsx', 'page.tsx', 'globals.css'):
        shutil.copy2(source / 'assets' / 'next-example' / name, root / 'app' / name)
    (root / 'package.json').write_text(json.dumps(PACKAGE, indent=2) + '\n', encoding='utf-8')
    (root / '.gitignore').write_text('node_modules/\n.next/\nnext-env.d.ts\n*.tsbuildinfo\n', encoding='utf-8')
    print(f'Created {root}. Run npm install, npm run build and npm run dev. '
          'Review dependency updates before production.')


if __name__ == '__main__':
    main()
