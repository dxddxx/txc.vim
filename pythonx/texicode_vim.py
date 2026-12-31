# pythonx/texicode_vim.py
# Classic Vim +python3. Calls Vim functions directly so rendered text is
# never interpolated into a Vim command string.
#
# TeXicode is vendored in pythonx/texicode/ so the plugin does not depend on
# the user's Python environment.

import vim

from texicode.pipeline import render_tex

# {bufnr: {region_id: {"prop_id": int}}}
_state = {}


def _fn(name):
    return vim.Function(name)


def _get_buf_state(bufnr):
    return _state.setdefault(bufnr, {})


def _find_math_region(line, col):
    """$...$ or $$...$$ on this line that contains col. Columns are 0-based."""
    import re
    for pattern in (r"\$\$(.+?)\$\$", r"\$(.+?)\$"):
        for match in re.finditer(pattern, line):
            if match.start() <= col <= match.end():
                return match.start(), match.end(), match.group(1)
    return None


def _ensure_type():
    # prop_type_get returns {} when the type does not exist.
    if len(_fn("prop_type_get")("TeXicodeRender")) == 0:
        _fn("prop_type_add")("TeXicodeRender", {
            "highlight": "Comment",
            "override": 1,
        })


def toggle():
    bufnr = int(vim.eval('bufnr("%")'))
    lnum = int(vim.eval('line(".")')) - 1
    col = int(vim.eval('col(".")')) - 1
    line = vim.current.buffer[lnum]

    region = _find_math_region(line, col)
    if not region:
        print("TeXicode: no math region under cursor")
        return

    start, end, tex = region
    region_id = f"{lnum}:{start}:{end}"
    state = _get_buf_state(bufnr)

    if region_id in state:
        _remove_overlay(bufnr, state[region_id]["prop_id"])
        del state[region_id]
        print("TeXicode: restored original")
        return

    try:
        rendered = render_tex(
            tex, False, False, "raw", {"fonts": "serif"})
        # One virtual-text item is a single line; Vim turns controls into spaces.
        rendered = rendered.split("\n", 1)[0]
    except Exception as exc:
        rendered = f"[render error: {exc}]"

    prop_id = _apply_overlay(bufnr, lnum, rendered)
    state[region_id] = {"prop_id": prop_id}
    print(f"TeXicode: rendered ({len(rendered)} chars)")


def _apply_overlay(bufnr, lnum, rendered):
    """Show rendered text after the line.

    text_align is only legal when the column is 0 (E1294). prop_add then
    assigns its own negative id; a caller-supplied id is ignored.
    """
    _ensure_type()
    prop_id = _fn("prop_add")(lnum + 1, 0, {
        "type": "TeXicodeRender",
        "text": rendered,
        "text_align": "after",
        "bufnr": bufnr,
    })
    return int(prop_id)


def _remove_overlay(bufnr, prop_id):
    _fn("prop_remove")({
        "id": int(prop_id),
        "bufnr": bufnr,
        "all": 1,
    })
