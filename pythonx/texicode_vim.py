# pythonx/texicode_vim.py
# Core logic for the TeXicode Vim plugin (classic Vim +python3)

import vim
import re

try:
    from texicode.pipeline import render_tex
except ImportError:
    def render_tex(*args, **kwargs):
        return "[TeXicode not installed - pipx install TeXicode]"

# Buffer-local state: {bufnr: {region_id: {...}}}
_state = {}

def _get_buf_state(bufnr):
    if bufnr not in _state:
        _state[bufnr] = {}
    return _state[bufnr]

def _find_math_region(line, col):
    """Very simple region finder for $...$ or $$...$$ on the current line.
    Returns (start_col, end_col, tex) or None. 0-based columns.
    """
    # Look for $$...$$ first
    for m in re.finditer(r'\$\$(.+?)\$\$', line):
        if m.start() <= col <= m.end():
            return m.start(), m.end(), m.group(1)
    # Then single $...$
    for m in re.finditer(r'\$(.+?)\$', line):
        if m.start() <= col <= m.end():
            return m.start(), m.end(), m.group(1)
    return None

def toggle():
    bufnr = int(vim.eval('bufnr("%")'))
    lnum = int(vim.eval('line(".")')) - 1          # 0-based
    col = int(vim.eval('col(".")')) - 1           # 0-based
    line = vim.current.buffer[lnum]

    region = _find_math_region(line, col)
    if not region:
        vim.command('echo "TeXicode: no math region under cursor"')
        return

    start, end, tex = region
    region_id = f"{lnum}:{start}:{end}"
    state = _get_buf_state(bufnr)

    # Already rendered? Toggle off
    if region_id in state:
        _remove_overlay(bufnr, region_id, state[region_id])
        del state[region_id]
        vim.command('echo "TeXicode: restored original"')
        return

    # Render
    try:
        rendered = render_tex(tex, debug=False, color=False, context="raw",
                              options={"fonts": "serif"})
        # For the simple version we only support single-line renders for in-place
        if "\n" in rendered:
            rendered = rendered.split("\n")[0] + " …"
    except Exception as e:
        rendered = f"[render error: {e}]"

    _apply_overlay(bufnr, lnum, start, end, rendered, region_id)
    state[region_id] = {
        "lnum": lnum,
        "start": start,
        "end": end,
        "rendered": rendered,
    }
    vim.command(f'echo "TeXicode: rendered ({len(rendered)} chars)"')

def _apply_overlay(bufnr, lnum, start, end, rendered, region_id):
    """Hide original range with conceal and show rendered text via text property.
    Note: classic Vim text properties are limited; this is a minimal first version.
    """
    # Define property type once
    vim.command('''
        if empty(prop_type_get('TeXicodeRender'))
            call prop_type_add('TeXicodeRender', {
                \ 'highlight': 'Comment',
                \ 'override': v:true,
                \ })
        endif
    ''')

    # For a true in-place replace we would conceal the original and place
    # virtual text. For the simplest working version we add the rendered
    # result as virtual text after the region (text_align='after').
    # Later we can switch to conceal + overlay.
    vim.command(f'''
        call prop_add({lnum + 1}, {start + 1}, {{
            \ 'type': 'TeXicodeRender',
            \ 'id': {hash(region_id) & 0x7fffffff},
            \ 'text': ' → {rendered}',
            \ 'text_align': 'after',
            \ }})
    ''')

def _remove_overlay(bufnr, region_id, info):
    prop_id = hash(region_id) & 0x7fffffff
    vim.command(f'call prop_remove({{"id": {prop_id}, "bufnr": {bufnr}}})')
