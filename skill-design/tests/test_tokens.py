"""Check opaque role pairs on a single themed root. No browser or packages required."""
from functools import lru_cache
from itertools import product
from pathlib import Path
import re
import unittest


ASSETS = Path(__file__).resolve().parents[1] / 'assets'
STYLES = ('soft', 'precise', 'expressive', 'focused', 'compact')
THEMES = ('light', 'dark', 'neutral')
ACCENTS = (
    [(None, None)]
    + [(None, name) for name in ('blue', 'green', 'violet', 'teal', 'rose', 'red', 'graphite')]
    + [('balanced', name) for name in ('red', 'violet', 'blue', 'green', 'graphite')]
)
BASE = ('canvas', 'surface', 'surface-muted', 'surface-raised', 'surface-overlay')
STATUS = ('success', 'warning', 'danger', 'info')
PALETTE = ('accent', 'accent-hover', 'on-accent', 'accent-soft', 'focus')
LAYOUT = ('panel-padding', 'group-gap', 'item-gap', 'title-size', 'title-leading',
          'title-weight', 'shadow-card', 'control-min-height', 'control-padding-x')


def read_rules():
    """Only :root and compound data attributes used by these CSS files.

    All have class-level specificity. Keep source order within each level.
    Fail on new syntax instead of silently ignoring selectors.
    """
    attr = re.compile(r'\[data-design-([\w-]+)(?:="([^"]+)")?\]')
    for filename in ('tokens.css', 'appearance-presets.css', 'font-presets.css'):
        css = (ASSETS / filename).read_text(encoding='utf-8')
        css = re.sub(r'/\*.*?\*/', '', css, flags=re.S)
        # Default motion preferences. The media block only overrides durations.
        css = re.sub(r'@media\s*\(prefers-reduced-motion:\s*reduce\)\s*'
                     r'\{\s*:root\s*\{[^{}]*\}\s*\}', '', css)
        for rule in css.split('}'):
            if not rule.strip():
                continue
            selectors, body = rule.split('{')
            declarations = {}
            for entry in body.split(';'):
                if entry.strip():
                    key, value = entry.strip().split(':', 1)
                    declarations[key.removeprefix('--design-')] = value.strip()
            for selector in selectors.split(','):
                selector = selector.strip()
                if selector != ':root' and attr.sub('', selector):
                    raise ValueError(f'Unsupported token selector: {selector}')
                conditions = attr.findall(selector)
                yield max(1, len(conditions)), conditions, declarations


RULES = sorted(read_rules(), key=lambda rule: rule[0])


def tokens(**attributes):
    values = {}
    for _, conditions, declarations in RULES:
        if all(attributes.get(k) and (not v or attributes[k] == v) for k, v in conditions):
            values.update(declarations)

    def resolve(name, visited=()):
        if name in visited:
            raise ValueError(f'Cyclic token: {name}')
        value = values[name]
        alias = re.fullmatch(r'var\(--design-([\w-]+)\)', value)
        return resolve(alias[1], visited + (name,)) if alias else value

    return {name: resolve(name) for name in values}


@lru_cache(maxsize=None)
def luminance(color):
    if not re.fullmatch(r'#[\da-fA-F]{6}', color):
        raise ValueError(f'Expected an opaque sRGB token: {color}')
    rgb = [channel / 255 for channel in bytes.fromhex(color[1:])]
    linear = [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in rgb]
    return sum(v * w for v, w in zip(linear, (.2126, .7152, .0722)))


class TokenTests(unittest.TestCase):
    def check_contrast(self, values, foregrounds, backgrounds, minimum):
        for fg, bg in product(foregrounds, backgrounds):
            low, high = sorted((luminance(values[fg]), luminance(values[bg])))
            self.assertGreaterEqual((high + .05) / (low + .05), minimum,
                                    f'{fg} {values[fg]} on {bg} {values[bg]}')

    def test_theme_style_accent_matrix(self):
        surfaces = BASE + ('accent-soft',) + tuple(role + '-soft' for role in STATUS)
        # Decorative borders and swatches are not functional UI indicators.
        indicators = ('focus', 'control-border', 'scrollbar-thumb', 'scrollbar-thumb-hover')
        for theme in THEMES:
            seen = set()
            for palette, accent in ACCENTS:
                options = dict(theme=theme, accent=accent, palette=palette, font='plex')
                base = tokens(**options)
                seen.add(tuple(base[role] for role in PALETTE))
                for style in STYLES:
                    with self.subTest(style=style, theme=theme, palette=palette, accent=accent):
                        t = tokens(style=style, **options)
                        self.assertEqual('accent-swatch' in t, palette == 'balanced')
                        for role in PALETTE + ('font-sans', 'font-heading', 'font-mono'):
                            self.assertEqual(t[role], base[role], role)
                        self.check_contrast(t, ('text', 'text-muted'), surfaces, 4.5)
                        self.check_contrast(t, indicators, surfaces, 3)
                        self.check_contrast(t, ('accent', 'accent-hover'), BASE + ('accent-soft',), 4.5)
                        self.check_contrast(t, ('on-accent',), ('accent', 'accent-hover'), 4.5)
                        for role in STATUS:
                            self.check_contrast(t, (role,), BASE + (role + '-soft',), 4.5)
            self.assertEqual(len(seen), 13, f'Missing or duplicate accent in {theme}')

    def test_styles_change_layout_independently_of_radius(self):
        styles = {name: tokens(style=name) for name in STYLES}
        self.assertTrue(set(LAYOUT) <= tokens().keys())
        self.assertEqual(len({tuple(t[k] for k in LAYOUT) for t in styles.values()}), 5)
        for t in styles.values():
            self.assertGreaterEqual(float(t['control-min-height'].removesuffix('rem')), 2.75)
            self.assertLess(float(t['item-gap'].removesuffix('px')),
                            float(t['group-gap'].removesuffix('px')))
        for role in ('panel-padding', 'group-gap', 'item-gap'):
            self.assertGreater(float(styles['soft'][role].removesuffix('px')),
                               float(styles['compact'][role].removesuffix('px')))

    def test_switch_away_from_medeo_with_stale_heading(self):
        for face in ('serif', 'pixel'):
            options = dict(heading='medeo-' + face, style='expressive')
            medeo = tokens(font='medeo', **options)
            self.assertEqual(medeo['font-heading'], medeo['font-' + face])
            self.assertIn('Medeo ' + face.title(), medeo['font-heading'])
            self.assertEqual(medeo['title-weight'], '400')
            for family in ('inter', 'roboto', 'geist', 'plex', 'manrope', 'segoe', None):
                with self.subTest(family=family, face=face):
                    switched = tokens(font=family, **options)
                    self.assertEqual(switched, tokens(font=family, style='expressive'))
                    self.assertEqual(switched['font-heading'], switched['font-sans'])


if __name__ == '__main__':
    unittest.main()
