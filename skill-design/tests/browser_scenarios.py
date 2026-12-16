"""Opt-in Playwright scenarios for the bundled examples only. No external pages."""
import argparse
import json
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


ASSETS = Path(__file__).resolve().parents[1] / 'assets'
STYLES = ('soft', 'precise', 'expressive', 'focused', 'compact')
THEMES = ('light', 'dark', 'neutral')


def check_width(page, width, context):
    overflow = page.evaluate("""() => {
        const nodes = [document.documentElement, ...document.querySelectorAll('.preview, .card, .panel, dialog[open]')];
        return nodes.filter(n => n.scrollWidth > n.clientWidth + 1).map(n => [n.tagName, n.className, n.scrollWidth]);
    }""")
    if overflow:
        raise AssertionError((width, context, overflow))


def comparison(page):
    page.goto((ASSETS / 'comparison/index.html').as_uri())
    page.locator('#compare').click()
    panels = page.locator('.preview')
    expect(panels).to_have_count(2)
    page.locator('#theme').select_option('dark')
    page.locator('#accents [data-design-accent=violet]').click()
    trigger = panels.last.locator('.add')
    trigger.focus()
    page.keyboard.press('Enter')
    expect(page.locator('#description')).to_be_focused()
    page.keyboard.press('Escape')
    expect(trigger).to_be_focused()
    trigger.click()
    page.locator('[type=submit]').click()
    expect(page.locator('#description')).to_have_attribute('aria-invalid', 'true')
    expect(page.locator('#description')).to_be_focused()
    name = 'Ёж • Long project ID ' + 'Z' * 40 + ' <b>'
    page.locator('#description').fill(name)
    page.locator('#amount').fill('48001')
    page.locator('[type=submit]').click()
    expect(page.locator('#amount')).to_be_focused()
    page.locator('#amount').fill('3 000')
    page.keyboard.press('Enter')
    expect(trigger).to_be_focused()
    for panel in panels.all():
        expect(panel.locator('.balance strong')).to_have_text('45 000 ₽')
        expect(panel.get_by_text(name, exact=True)).to_have_count(1)
    page.locator('#styles [value=expressive]').click()
    with page.expect_download() as downloaded:
        page.locator('#download').click()
    config = json.loads(downloaded.value.path().read_text(encoding='utf-8'))
    if config != dict(style='expressive', theme='dark', accent='violet'):
        raise AssertionError(config)
    page.locator('#compare').click()
    for width in (1440, 768, 320):
        page.set_viewport_size(dict(width=width, height=800))
        if page.locator('#toolbar').is_hidden():
            page.locator('#options').click()
        for theme in THEMES:
            page.locator('#theme').select_option(theme)
            for style in STYLES:
                page.locator(f'#styles [value={style}]').click()
                expect(panels).to_have_attribute('data-design-theme', theme)
                expect(panels).to_have_attribute('data-design-accent', 'violet')
                if style == 'compact':
                    page.locator('summary').click()
                expect(page.get_by_text(name, exact=True)).to_be_visible()
                expect(panels).to_contain_text('45 000 ₽')
                check_width(page, width, (style, theme))
    page.locator('#reset').click()
    expect(panels).to_contain_text('48 000 ₽')
    page.evaluate("document.documentElement.style.fontSize = '200%'")
    for style in STYLES:
        page.locator(f'#styles [value={style}]').click()
        check_width(page, 320, (style, 'double text size'))


def glass(page):
    page.goto('about:blank')
    for sheet in ('tokens.css', 'appearance-presets.css', 'glass.css'):
        page.add_style_tag(path=str(ASSETS / sheet))
    module = (ASSETS / 'glass-controls.js').read_text(encoding='utf-8')
    page.add_script_tag(type='module', content=module + '\nwindow.dispose = mountGlassControls(document.body);')
    root = page.locator('html')
    toggle = page.get_by_role('switch')
    slider = page.get_by_role('slider')
    root.evaluate("node => node.dataset.designTheme = 'neutral'")
    toggle.press('Space')
    expect(slider).to_be_enabled()
    slider.evaluate("node => {node.value = '20'; node.dispatchEvent(new Event('input'))}")
    expect(slider).to_have_value('20')
    root.evaluate("node => node.dataset.designTheme = 'dark'")
    expect(slider).to_have_value('14')
    root.evaluate("node => node.dataset.designTheme = 'neutral'")
    expect(slider).to_have_value('20')
    page.emulate_media(forced_colors='active')
    expect(slider).to_be_disabled()
    expect(root).to_have_attribute('data-design-glass', 'off')
    page.emulate_media(forced_colors='none')
    expect(slider).to_have_value('20')
    root.evaluate("node => node.style.setProperty('--design-text', 'CanvasText')")
    expect(toggle).to_be_disabled()
    page.evaluate('window.dispose()')
    expect(toggle).to_have_count(0)
    if root.get_attribute('data-design-glass') is not None:
        raise AssertionError('The glass setting was not restored')


def next_example(page, port):
    page.goto(f'http://127.0.0.1:{port}/', wait_until='networkidle')
    field = page.locator('#project-name')
    page.locator('button[type=submit]').click()
    result = page.locator('[role=status]')
    expect(result).not_to_be_empty()
    field.fill('')
    expect(result).to_be_empty()
    page.locator('button[type=submit]').click()
    expect(field).to_be_focused()
    expect(field).to_have_attribute('aria-invalid', 'true')
    error = page.locator('#project-details').get_by_role('alert')
    expect(error).to_be_visible()
    field.fill('Сфера')
    expect(error).to_have_count(0)
    field.press('Enter')
    expect(result).not_to_be_empty()
    for theme in THEMES:
        page.locator('select').last.select_option(theme)
        for style in STYLES:
            page.locator('select').first.select_option(style)
            expect(page.locator('html')).to_have_attribute('data-design-style', style)
            expect(page.locator('html')).to_have_attribute('data-design-theme', theme)
            if style == 'compact' and field.is_hidden():
                page.locator('[aria-controls=project-details]').click()
            expect(field).to_have_value('Сфера')
            check_width(page, 320, (style, theme))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--executable', help='Path to Chromium or Chrome')
    parser.add_argument('--next-port', type=int, help='Also exercise the generated example running locally')
    args = parser.parse_args()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=args.executable)
        try:
            page = browser.new_page(viewport=dict(width=1440, height=800))
            page.set_default_timeout(5000)
            errors = []
            page.on('pageerror', lambda error: errors.append(str(error)))
            comparison(page)
            glass(page)
            if args.next_port:
                next_example(page, args.next_port)
            if errors:
                raise AssertionError(errors)
            print('Passed: comparison, glass' + (', Next.js' if args.next_port else ''))
        finally:
            browser.close()


if __name__ == '__main__':
    main()
