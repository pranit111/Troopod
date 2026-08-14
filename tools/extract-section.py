#!/usr/bin/env python3
"""Extract a section's HTML + the CSS rules its classes use, from the prototype.

Usage: python3 tools/extract-section.py SECTION_ID [--css-only]
"""
import re, sys, subprocess

proto = 'reference/purelane-homepage.html'
html = open(proto).read()
sid = sys.argv[1]

# --- section HTML ---
m = re.search(r'<section[^>]*(?:id="%s"|class="[^"]*%s[^"]*")[^>]*>.*?</section>' % (sid, sid), html, re.S)
if not m:
    print(f'no section found for {sid}', file=sys.stderr)
    sys.exit(1)
sec = m.group(0)

# classes used in the section
classes = set()
for cm in re.findall(r'class="([^"]*)"', sec):
    classes.update(cm.split())
# also pseudo/compound states from CSS
css = re.search(r'<style>(.*?)</style>', html, re.S).group(1)

# selectors that mention any of these classes
rules = []
for r in re.findall(r'([^{}]+)\{([^{}]*)\}', css):
    sel, body = r[0].strip(), r[1].strip()
    if any(re.search(r'\.%s(?![-\w])' % re.escape(c), sel) for c in classes):
        rules.append(sel + ' {' + body + '}')

if '--css-only' in sys.argv:
    print('\n'.join(rules))
else:
    print('===== HTML =====')
    print(sec[:3000])
    print('===== CSS (%d rules) =====' % len(rules))
    print('\n'.join(rules[:200]))
