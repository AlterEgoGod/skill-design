"""Local contrast and font coverage checks. No network or mutations."""
import argparse
import json
import re
import sys

def color(value):
    if not re.fullmatch(r'#[0-9a-fA-F]{6}', value):
        raise argparse.ArgumentTypeError('Use opaque sRGB #RRGGBB')
    return value

def luminance(value):
    rgb=[int(value[i:i+2],16)/255 for i in (1,3,5)]
    rgb=[v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in rgb]
    return sum(v*w for v,w in zip(rgb,(.2126,.7152,.0722)))

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    commands=parser.add_subparsers(dest='command',required=True)
    contrast=commands.add_parser('contrast')
    contrast.add_argument('--foreground',type=color,required=True)
    contrast.add_argument('--background',type=color,required=True)
    contrast.add_argument('--require',choices=['normal-text','large-text','non-text'],help='Strict threshold: exit 1 on failure, 0 on pass; without this flag only report.')
    font=commands.add_parser('font')
    font.add_argument('path')
    font.add_argument('--require-chars', help='Require these characters in addition to the EN and RU alphabets.')
    args=parser.parse_args()
    if args.command=='contrast':
        a,b=sorted([luminance(args.foreground),luminance(args.background)])
        ratio=(b+.05)/(a+.05)
        result={'ratio':ratio,'normal_text_AA':ratio>=4.5,'large_text_AA':ratio>=3,'non_text_threshold':ratio>=3}
        if args.require:
            threshold=4.5 if args.require=='normal-text' else 3
            result.update(required=args.require,threshold=threshold,passed=ratio>=threshold)
        print(json.dumps(result))
        return 1 if args.require and not result['passed'] else 0
    try:
        from fontTools.ttLib import TTFont
    except ImportError:
        print('Font inspection requires FontTools; WOFF2 also requires Brotli.',file=sys.stderr)
        return 2
    groups = {
        'EN': 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz',
        'RU': 'АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯабвгдеёжзийклмнопрстуфхцчшщъыьэюя',
        'symbols': '0123456789₽$€—№',
    }
    if args.require_chars is not None:
        groups['required'] = ''.join(dict.fromkeys(args.require_chars))
    try:
        with TTFont(args.path) as data:
            cmap = data.getBestCmap() or {}
            result = {'family': data['name'].getDebugName(1),
                      'version': data['name'].getDebugName(5), 'groups': {}}
            for key, chars in groups.items():
                missing = [c for c in chars if ord(c) not in cmap]
                result['groups'][key] = {'supported': len(chars) - len(missing),
                                         'total': len(chars), 'missing': missing}
    except Exception as error:
        print('Could not inspect font: '+str(error),file=sys.stderr)
        return 2
    print(json.dumps(result,ensure_ascii=True))
    return 1 if any(group['missing'] for key, group in result['groups'].items() if key != 'symbols') else 0

if __name__=='__main__':
    sys.exit(main())
