#!/usr/bin/env python3
"""Generate dark-mode tokens for styles.css and the dark-inline.css translation layer.
Usage: darkgen.py <repo_dir>
"""
import re, sys, os
from collections import Counter

REPO = sys.argv[1]
INLINE_ONLY = '--inline-only' in sys.argv  # only rebuild dark-inline.css (leave styles.css alone)

# ── TOKENS: name -> (light, dark). Light values are the exact existing colours,
#    so light mode renders identically.
TOKENS = [
  # page / surfaces
  ('bg',          '#f4f7fb', '#0f1623'),
  ('surface',     '#ffffff', '#182130'),
  ('surface-2',   '#f9fafb', '#1c2636'),
  ('hover',       '#f8fafc', '#223044'),
  ('panel',       '#f0f4f8', '#222d3e'),
  ('chrome',      '#002868', '#121b2a'),   # top bar + sidebar
  # lines
  ('line',        '#d1dae8', '#334155'),
  ('line-soft',   '#edf1f7', '#263142'),
  ('line-strong', '#b4bfcc', '#4b5a70'),
  # text
  ('text',        '#111827', '#e6ebf2'),
  ('text-2',      '#374151', '#cbd5e1'),
  ('text-3',      '#4b5563', '#a9b4c4'),
  ('muted',       '#6b7280', '#94a3b8'),
  ('faint',       '#9ca3af', '#7c8a9e'),
  ('placeholder', '#b4bfcc', '#5d6b80'),
  ('link',        '#0066cc', '#60a5fa'),
  ('navy-text',   '#002868', '#93c5fd'),
  ('btn-blue',    '#0066cc', '#2563eb'),
  ('btn-blue-dk', '#0052a3', '#1d4ed8'),
  ('navy-fill',   '#002868', '#1e3a8a'),   # navy badges/buttons with white text
  # tints: bg, stronger bg, text, border
  ('green-bg',  '#f0fdf4', '#12291b'), ('green-bg2', '#dcfce7', '#163522'),
  ('green-tx',  '#16a34a', '#4ade80'), ('green-bd',  '#86efac', '#1f6b3a'),
  ('teal-bg',   '#e8f7f5', '#0f2e2b'), ('teal-bg2',  '#d0efeb', '#14403b'),
  ('teal-tx',   '#00695c', '#5eead4'), ('teal-bd',   '#99d6d0', '#1f6f66'),
  ('amber-bg',  '#fffbeb', '#2d2410'), ('amber-bg2', '#fef3c7', '#3a2e12'),
  ('amber-tx',  '#b45309', '#fbbf24'), ('amber-bd',  '#fcd34d', '#6b5414'),
  ('blue-bg',   '#eff6ff', '#15253f'), ('blue-bg2',  '#dbeafe', '#1b3154'),
  ('blue-tx',   '#1d4ed8', '#93c5fd'), ('blue-bd',   '#bfdbfe', '#2c4a7a'),
  ('red-bg',    '#fef2f2', '#2e1719'), ('red-bg2',   '#fee2e2', '#3d1c1f'),
  ('red-tx',    '#dc2626', '#f87171'), ('red-bd',    '#fca5a5', '#7f2a2a'),
  ('orange-bg', '#fff7ed', '#2e1d10'), ('orange-bg2','#ffedd5', '#3d2614'),
  ('orange-tx', '#ea580c', '#fb923c'), ('orange-bd', '#fed7aa', '#7c3f12'),
  ('purple-bg', '#fdf4ff', '#261a3a'), ('purple-bg2','#ede9fe', '#2f2150'),
  ('purple-tx', '#7c3aed', '#c4b5fd'), ('purple-bd', '#d8b4fe', '#5b3f8c'),
]
TOK = {n: (l, d) for n, l, d in TOKENS}

def norm(h):
    h = h.lower()
    if len(h) == 4:
        h = '#' + ''.join(c * 2 for c in h[1:])
    return h

# ── light hex -> token, per kind of property
BG = {
  '#ffffff':'surface', '#f9fafb':'surface-2', '#f8fafc':'hover', '#fafafa':'surface-2', '#fafbfc':'surface-2',
  '#f0f4f8':'panel', '#f1f5f9':'panel', '#f3f4f6':'panel', '#e8edf5':'panel', '#eef2f7':'panel',
  '#f4f7fb':'bg', '#e5e7eb':'line', '#d1dae8':'line', '#c8d0dc':'line', '#e2e8f0':'line', '#edf1f7':'line-soft',
  '#f0fdf4':'green-bg', '#dcfce7':'green-bg2', '#e8f7f5':'teal-bg', '#d0efeb':'teal-bg2',
  '#fffbeb':'amber-bg', '#fef9c3':'amber-bg', '#fef3c7':'amber-bg2',
  '#eff6ff':'blue-bg', '#e8f4ff':'blue-bg', '#eef2ff':'blue-bg', '#dbeafe':'blue-bg2',
  '#fef2f2':'red-bg', '#fee2e2':'red-bg2', '#fff7ed':'orange-bg', '#ffedd5':'orange-bg2',
  '#fdf4ff':'purple-bg', '#f5f3ff':'purple-bg', '#faf5ff':'purple-bg', '#ede9fe':'purple-bg2',
}
TX = {
  '#111827':'text', '#111111':'text', '#000000':'text', '#1f2937':'text', '#0f172a':'text', '#1a1a2e':'text',
  '#374151':'text-2', '#334155':'text-2', '#333333':'text-2', '#444444':'text-2',
  '#4b5563':'text-3', '#475569':'text-3', '#555555':'text-3', '#666666':'text-3',
  '#6b7280':'muted', '#888888':'muted', '#64748b':'muted',
  '#9ca3af':'faint', '#999999':'faint', '#aaaaaa':'faint', '#94a3b8':'faint',
  '#b4bfcc':'placeholder', '#bbbbbb':'placeholder', '#c4cfdb':'placeholder',
  '#0066cc':'link', '#0077b6':'link', '#002868':'navy-text', '#1a3a6a':'navy-text', '#003366':'navy-text',
  '#0055a0':'navy-text', '#0047ab':'navy-text', '#1e3a8a':'navy-text',
  '#1d4ed8':'blue-tx', '#1e40af':'blue-tx', '#2563eb':'blue-tx',
  '#16a34a':'green-tx', '#15803d':'green-tx', '#1a5c1a':'green-tx', '#166534':'green-tx',
  '#00695c':'teal-tx',
  '#b45309':'amber-tx', '#c07000':'amber-tx', '#b8860b':'amber-tx', '#d97706':'amber-tx', '#92400e':'amber-tx', '#a16207':'amber-tx',
  '#dc2626':'red-tx', '#b91c1c':'red-tx', '#991b1b':'red-tx',
  '#ea580c':'orange-tx', '#c2410c':'orange-tx', '#9a3412':'orange-tx',
  '#7c3aed':'purple-tx', '#5b21b6':'purple-tx', '#6d28d9':'purple-tx',
}
BD = {
  '#d1dae8':'line', '#cbd5e1':'line', '#d0d8e8':'line', '#e5e7eb':'line', '#cccccc':'line', '#dddddd':'line', '#e2e8f0':'line',
  '#e8edf5':'line-soft', '#eef2f7':'line-soft', '#eeeeee':'line-soft', '#f0f0f0':'line-soft', '#e6ecf5':'line-soft',
  '#eef1f6':'line-soft', '#edf1f7':'line-soft', '#f0f4f8':'line-soft',
  '#b4bfcc':'line-strong', '#c4cfdb':'line-strong', '#9ca3af':'line-strong', '#c8d0dc':'line-strong',
  '#fed7aa':'orange-bd', '#fde68a':'amber-bd', '#fcd34d':'amber-bd', '#fca5a5':'red-bd', '#fecaca':'red-bd',
  '#c4b5fd':'purple-bd', '#d8b4fe':'purple-bd', '#ddd6fe':'purple-bd', '#86efac':'green-bd', '#bbf7d0':'green-bd',
  '#bfdbfe':'blue-bd', '#93c5fd':'blue-bd', '#99d6d0':'teal-bd',
}

def rgb(h):
    h = norm(h)
    return 'rgb(%d, %d, %d)' % (int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16))

# ─────────────────────────── 1. styles.css ───────────────────────────
css_path = os.path.join(REPO, 'styles.css')
css = open(css_path, encoding='utf-8').read()

# strip any previous generated token block (idempotent)
css = re.sub(r'/\* ── THEME TOKENS \(generated\).*?/\* ── END THEME TOKENS ── \*/\n', '', css, flags=re.S)
css = css.replace('\ntest123\n', '\n')  # stray line that broke the next rule

# Overrides for specific selectors where meaning differs from the generic map
SPECIAL = {
  ('.topbar', 'background'): 'chrome', ('.sidebar', 'background'): 'chrome',
  ('.btn.primary', 'background'): 'btn-blue', ('.btn.primary', 'border-color'): 'btn-blue-dk',
  ('.btn.primary:hover', 'background'): 'btn-blue-dk',
  ('.cb:checked', 'border-color'): 'btn-blue', ('.cb:checked', 'background-color'): 'btn-blue',
  ('.ep-num', 'background'): 'navy-fill', ('.step-num', 'background'): 'navy-fill',
  ('.connect-btn', 'background'): 'navy-fill', ('.toast', 'background'): 'navy-fill',
  ('.auth-btn', 'background'): 'navy-fill',
}

def convert_block(selector, body):
    sel = selector.strip()
    def repl_decl(m):
        prop, val = m.group(1), m.group(2)
        p = prop.strip().lower()
        key = (sel, p)
        def sub_hex(hm):
            h = norm(hm.group(0))
            if key in SPECIAL:
                t = SPECIAL[key]
            elif p == 'color' or p.endswith('-color') and p.startswith('outline'):
                t = TX.get(h)
                if h == '#ffffff': t = None          # white text on coloured fills stays white
            elif p.startswith('background'):
                t = BG.get(h)
            elif p.startswith('border') or p == 'box-shadow':
                t = BD.get(h) or {'#0066cc':'link','#dc2626':'red-tx','#16a34a':'green-tx','#7c3aed':'purple-tx',
                                  '#1d4ed8':'blue-tx','#f59e0b':None,'#00897b':None,'#ea580c':'orange-tx'}.get(h)
            else:
                t = None
            if t and norm(TOK[t][0]) != h and key not in SPECIAL:
                # token's light value differs from the original: keep exact light colour via fallback var
                return 'var(--%s-x%s)' % (t, h[1:])
            return 'var(--%s)' % t if t else hm.group(0)
        return prop + ':' + re.sub(r'#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b', sub_hex, val)
    return re.sub(r'([a-zA-Z-]+)\s*:\s*([^;{}]+)', repl_decl, body)

# work only outside @media print and print-head rules
out, i = [], 0
pm = css.find('@media print{')
pend = css.find('\n}\n', pm) + 3
head, printblk, tail = css[:pm], css[pm:pend], css[pend:]
def conv(text):
    def rule(m):
        sel, body = m.group(1), m.group(2)
        if '.ph-' in sel or '.print-head' in sel or sel.strip().startswith('@'):
            return m.group(0)
        return sel + '{' + convert_block(sel, body) + '}'
    return re.sub(r'([^{}]+)\{([^{}]*)\}', rule, text)
head, tail = conv(head), conv(tail)

# collect the "-x" alias tokens actually used (e.g. --hover-xf8fafc)
used_alias = sorted(set(re.findall(r'--([a-z0-9-]+?)-x([0-9a-f]{6})\b', head + tail)))

def root_vars(which):
    lines = ['--%s:%s' % (n, l if which == 'light' else d) for n, l, d in TOKENS]
    for t, hx in used_alias:
        lines.append('--%s-x%s:%s' % (t, hx, ('#' + hx) if which == 'light' else TOK[t][1]))
    return ';'.join(lines)

legacy_dark = ('--cb-navy:#93c5fd;--cb-blue:#2563eb;--cb-blue-dk:#1d4ed8;--cb-bg:#0f1623;--cb-panel:#222d3e;'
               '--cb-card:#182130;--cb-border:#334155;--cb-text:#e6ebf2;--cb-sec:#a9b4c4;--cb-muted:#7c8a9e;'
               '--cb-green:#4ade80;--cb-red:#f87171;--cb-amber:#fbbf24')
token_block = (
  '/* ── THEME TOKENS (generated) ───────────────────────────────────\n'
  '   Light values = the original colours. Dark values apply when <html data-theme="dark">.\n'
  '   Use var(--token) for any new colour so it works in both themes. */\n'
  ':root{' + root_vars('light') + '}\n'
  ':root[data-theme="dark"]{color-scheme:dark;' + root_vars('dark') + ';' + legacy_dark + '}\n'
  '/* ── END THEME TOKENS ── */\n'
)
# body text should follow the theme
lines = head.split('\n')
lines.insert(2, token_block.rstrip('\n'))
head = '\n'.join(lines)
if not INLINE_ONLY:
    open(css_path, 'w', encoding='utf-8').write(head + printblk + tail)

# ─────────────────── 2. dark-inline.css translation layer ───────────────────
import colorsys
app = open(os.path.join(REPO, 'app.js'), encoding='utf-8').read()
HEX = r'#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b'

def hls(h):
    h = norm(h); return colorsys.rgb_to_hls(*[int(h[i:i+2], 16) / 255 for i in (1, 3, 5)])

def auto_dark(h):
    """Pale background not in the BG map → dark tint of the same hue (v3.10.437)."""
    hh, l, s = hls(h)
    if s < 0.12:
        return TOK['surface'][1] if l > 0.95 else TOK['panel'][1]
    r, g, b = colorsys.hls_to_rgb(hh, 0.16, min(s, 0.45))
    return '#%02x%02x%02x' % tuple(round(x * 255) for x in (r, g, b))

# Every colour the portal can put in a BACKGROUND, and the literal spellings seen (#fff vs #ffffff)
bg_lits = {}
def note_bg(lit): bg_lits.setdefault(norm(lit), set()).add(lit.lower())
for lit in re.findall(r'(?<![a-z-])background(?:-color)?:(' + HEX + ')', app): note_bg(lit)
for m in re.finditer(r'(?<![a-z-])background(?:-color)?:\$\{([^}]{0,400})\}', app):     # ternaries
    for lit in re.findall(HEX, m.group(1)): note_bg(lit)
for lit in re.findall(r"\bbg:\s*'(" + HEX + ")'", app): note_bg(lit)                     # {bg:'#..'} maps
for m in re.finditer(r'function \w*[Bb]g\(.*?\n\}|  function \w*[Bb]g\([^\n]*', app, re.S):  # blockBg, cellBg…
    for lit in re.findall(HEX, m.group(0)): note_bg(lit)

AUTO = {h: auto_dark(h) for h in bg_lits if h not in BG and hls(h)[1] >= 0.85}
# Bright/mid "fill" backgrounds left as they are (pills, approved/in-progress cards…): text on them
# must keep its original dark colour, or it turns light-on-bright and unreadable (contrast guard).
STRONG = sorted(h for h in bg_lits if h not in BG and h not in AUTO and 0.30 <= hls(h)[1] < 0.85)

groups = {}  # (cssprop, value) -> [selectors]; value = 'var(--token)' or a literal colour
def add(cssprop, val, sel): groups.setdefault((cssprop, val), []).append(sel)

def decl_sels(prop, lit):
    decl = '%s:%s' % (prop, lit)
    if len(lit) == 4:   # 3-digit hex needs a terminator so #fff doesn't match #fff7ed
        return ['[style^="%s;" i]' % decl, '[style="%s" i]' % decl, '[style*=";%s;" i]' % decl,
                '[style$=";%s" i]' % decl, '[style*="%s!" i]' % decl]
    return ['[style^="%s" i]' % decl, '[style*=";%s" i]' % decl]
def rgb_sels(prop, h):
    d2 = '%s: %s' % (prop, rgb(h)); return ['[style^="%s" i]' % d2, '[style*="; %s" i]' % d2]

# backgrounds (mapped tokens + automatic dark tints)
for h, lits in bg_lits.items():
    val = ('var(--%s)' % BG[h]) if h in BG else AUTO.get(h)
    if not val: continue
    for lit in lits:
        for prop in ('background', 'background-color'):
            for sl in decl_sels(prop, lit): add('background-color', val, sl)
    for prop in ('background', 'background-color'):
        for sl in rgb_sels(prop, h): add('background-color', val, sl)

# text
tx_lits = {}
for lit in re.findall(r'(?<![a-z-])color:(' + HEX + ')', app): tx_lits.setdefault(norm(lit), set()).add(lit.lower())
for m in re.finditer(r'(?<![a-z-])color:\$\{([^}]{0,400})\}', app):
    for lit in re.findall(HEX, m.group(1)): tx_lits.setdefault(norm(lit), set()).add(lit.lower())
for h, lits in tx_lits.items():
    tok = TX.get(h)
    if not tok: continue
    for lit in lits:
        for sl in decl_sels('color', lit): add('color', 'var(--%s)' % tok, sl)
    for sl in rgb_sels('color', h): add('color', 'var(--%s)' % tok, sl)

# borders: exact side/width/style combos present in app.js
side_prop = {'border':'border-color', 'border-top':'border-top-color', 'border-bottom':'border-bottom-color',
             'border-left':'border-left-color', 'border-right':'border-right-color'}
for side, w, st, hexraw in set(re.findall(r'(?<![a-z-])(border(?:-top|-bottom|-left|-right)?):([0-9.]+px) (solid|dashed|dotted) (' + HEX + ')', app)):
    h = norm(hexraw); tok = BD.get(h)
    if not tok: continue
    lit = hexraw.lower(); decl = '%s:%s %s %s' % (side, w, st, lit)
    sels = ['[style*="%s;" i]' % decl, '[style$="%s" i]' % decl] if len(lit) == 4 else ['[style*="%s" i]' % decl]
    for sl in sels: add(side_prop[side], 'var(--%s)' % tok, sl)
    add(side_prop[side], 'var(--%s)' % tok, '[style*="%s: %s %s %s" i]' % (side, w, st, rgb(h)))
for hexraw in set(re.findall(r'(?<![a-z-])border-color:(#[0-9a-fA-F]{6})\b', app)):
    h = norm(hexraw); tok = BD.get(h)
    if tok: add('border-color', 'var(--%s)' % tok, '[style*="border-color:%s" i]' % hexraw.lower())

guard = []
for h in STRONG:
    for lit in sorted(bg_lits[h]):
        guard += ['[style*="background:%s" i]' % lit, '[style*="background-color:%s" i]' % lit]
    guard += ['[style*="background: %s" i]' % rgb(h)]

n_sel = sum(len(v) for v in groups.values())
parts = ['/* dark-inline.css — GENERATED by .claude/darkgen.py. Loaded only when dark mode is on (applyTheme in app.js).\n'
         '   Swaps light colours written directly into screens (inline style="...") for dark equivalents.\n'
         '   Pale backgrounds not in the token map get an automatic dark tint of the same hue.\n'
         '   Contrast guard: text sitting on a bright fill (pills, approved cards…) keeps its own dark colour.\n'
         '   Regenerate: python3 .claude/darkgen.py . --inline-only\n'
         '   Selectors: %d · auto-darkened backgrounds: %d · guarded bright fills: %d */' % (n_sel, len(AUTO), len(STRONG))]
for (cssprop, val), sels in sorted(groups.items()):
    sels = sorted(set(sels))
    if cssprop == 'color' and guard:
        parts.append(':root[data-theme="dark"] :is(%s):not(%s){color:%s!important}' % (',\n'.join(sels), ','.join(guard), val))
    else:
        parts.append('%s{%s:%s!important}' % (',\n'.join(':root[data-theme="dark"] %s' % sl for sl in sels), cssprop, val))
open(os.path.join(REPO, 'dark-inline.css'), 'w', encoding='utf-8').write('\n'.join(parts) + '\n')
print('selectors:', n_sel, '| auto-darkened:', len(AUTO), '| guarded fills:', len(STRONG))
print('AUTO sample:', dict(list(sorted(AUTO.items()))[:8]))
print('STRONG:', STRONG)
