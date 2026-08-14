#!/usr/bin/env python3
"""Prune assets/purelane.css to the rules the shipped sections actually use.

Usage: python3 tools/prune_css.py [page.html] [--in-place]
With --in-place, overwrites assets/purelane.css (backs up first).
Without it, prints size stats and writes assets/purelane.pruned.css.
"""
import os
import re
import sys

USED_CLASSES = set("""
sec wrap panel-head kicker rule lede d1 d2 d3 body-s rv rv-d1 rv-d2 rv-d3
rv-d4 lime glass glass-2 btn btn-primary btn-ghost btn-sm card shot pill rate
pr shelf comborail combo hero-combo tray save flag stack it plus body inc prow
fine cnt tag qty price tierpix tier best tiers revband revhead agg st revrail
revtrack rcard who hero hero-grid hero-copy hero-prod hero-cta badges badge bi
badgestrip hstage hslide hp ptag lbl val cut hdots swipecue railnote pimg
in on hs1 hs2 hs3 d1 d2 d3 d4 d5 scene s1 s2 s3 s4 wl wl-a wl-b wl-c wl-s
bub vig water scenes header-announcement announcement
""".split())

KEEP_KEYWORDS = ('@keyframes', '@font-face', '@supports', ':root', 'html',
                 'body', '::selection', '--', 'focus-visible')


def split_rules(css):
    """Yield (selector, body) pairs, handling @media nesting."""
    depth = 0
    out = []
    buf = ''
    for ch in css:
        buf += ch
        if ch == '{':
            depth += 1
        elif ch == '}':
            depth -= 1
            if depth == 0:
                out.append(buf)
                buf = ''
    return out


def used_selector(sel):
    classes = set(re.findall(r'\.([a-zA-Z][\w-]*)', sel))
    if classes & USED_CLASSES:
        return True
    return any(k in sel for k in KEEP_KEYWORDS)


def prune(css):
    out = []
    for block in split_rules(css):
        sel, _, body = block.partition('{')
        body = body[:-1]  # strip closing }
        if sel.strip().startswith('@media'):
            inner = [b for b in split_rules(body)
                     if used_selector(b.partition('{')[0])]
            if inner:
                out.append(sel + '{' + ''.join(inner) + '}')
        elif used_selector(sel):
            out.append(block)
    return ''.join(out)


def main():
    page = sys.argv[1] if len(sys.argv) > 1 and os.path.exists(sys.argv[1]) else None
    if page:
        html = open(page).read()
        USED_CLASSES.update(
            c for cm in re.findall(r'class="([^"]*)"', html) for c in cm.split())
    css = open('assets/purelane.css').read()
    pruned = prune(css)
    print(f'original: {len(css):>6} bytes, {len(split_rules(css))} rules')
    print(f'pruned:   {len(pruned):>6} bytes, {len(split_rules(pruned))} rules')
    if '--in-place' in sys.argv:
        os.rename('assets/purelane.css', 'assets/purelane.css.bak')
        open('assets/purelane.css', 'w').write(pruned)
        print('wrote assets/purelane.css (backup: assets/purelane.css.bak)')
    else:
        open('assets/purelane.pruned.css', 'w').write(pruned)
        print('wrote assets/purelane.pruned.css (dry run)')


if __name__ == '__main__':
    main()
