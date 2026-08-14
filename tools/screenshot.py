#!/usr/bin/env python3
"""Screenshot the prototype and the dev-theme preview side by side.

Usage:
  python3 tools/screenshot.py 1440 [prototype.html]   -> /tmp/shots/proto-1440.png
  python3 tools/screenshot.py 1440 theme              -> /tmp/shots/theme-1440.png
Captures full page after force-showing .rv reveals so sections aren't blank.
"""
import sys

from playwright.sync_api import sync_playwright

REVEAL_OVERRIDE = '.rv{opacity:1!important;transform:none!important;filter:none!important}'

def shot(page, width, path):
    page.set_viewport_size({'width': width, 'height': 900})
    page.add_style_tag(content=REVEAL_OVERRIDE)
    page.wait_for_timeout(1200)
    page.screenshot(path=path, full_page=True)
    print(f'wrote {path}')

def main():
    width = int(sys.argv[1]) if len(sys.argv) > 1 else 1440
    mode = sys.argv[2] if len(sys.argv) > 2 else 'proto'
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        if mode == 'theme':
            page.goto('https://ezzzgv-sg.myshopify.com/password')
            page.context.request.post('https://ezzzgv-sg.myshopify.com/password', form={
                'form_type': 'storefront_password',
                'utf8': '✓',
                'password': 'seuwol',
            })
            page.goto('https://ezzzgv-sg.myshopify.com/?preview_theme_id=154174095539')
        else:
            page.goto('file:///home/pranit/WORK/Assigments/purelane-dawn/reference/purelane-homepage.html')
        page.wait_for_load_state('networkidle')
        page.wait_for_timeout(1000)
        if len(sys.argv) > 3 and sys.argv[3] == 'dump':
            print(page.evaluate("""() => {
              const out = {scrollH: document.documentElement.scrollHeight};
              for (const sel of ['.header-wrapper', '.hero', '#shop', '#combos', '#bundles', '#reviews', '.scenes', '.water', '.badges', '.footer']) {
                const el = document.querySelector(sel);
                if (!el) { out[sel] = null; continue; }
                const r = el.getBoundingClientRect();
                const bg = getComputedStyle(el).backgroundColor;
                out[sel] = {top: Math.round(r.top + scrollY), h: Math.round(r.height), bg};
              }
              return out;
            }"""))
        else:
            shot(page, width, f'/tmp/shots/{"theme" if mode == "theme" else "proto"}-{width}.png')
        browser.close()

if __name__ == '__main__':
    main()
