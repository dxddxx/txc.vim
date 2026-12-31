# pythonx/texicode_vim.py
# Classic Vim +python3. Calls Vim functions directly so rendered text is
# never interpolated into a Vim command string.
#
# TeXicode is vendored in pythonx/texicode/.

import re
import vim

from texicode.pipeline import render_tex

# bufnr -> {"enabled": bool, "regions": {id: {...}}, "revealed": id|None}
_buffers = {}

_BLOCK = re.compile(r"\$\$(.+?)\$\$|\\\[(.+?)\\\]", re.DOTALL)
_INLINE = re.compile(r"\$(.+?)\$|\\\((.+?)\\\)")


def _fn(name):
    return vim.Function(name)


def _buf_state(bufnr):
    return _buffers.setdefault(bufnr, {
        "enabled": False,
        "regions": {},
        "revealed": None,
    })


def _ensure_type():
    if len(_fn("prop_type_get")("TeXicodeRender")) == 0:
        _fn("prop_type_add")("TeXicodeRender", {
            "highlight": "Comment",
            "override": 1,
        })


def _render(tex):
    art = render_tex(tex, False, False, "raw", {"fonts": "serif"})
    return art.split("\n")


def _scan(bufnr):
    """Find inline and block regions. Blocks win over inlines they overlap."""
    lines = vim.buffers[bufnr][:]
    text = "\n".join(lines)
    regions = []

    # Map a character offset in `text` to (0-based line, 0-based col).
    offsets = []
    pos = 0
    for i, line in enumerate(lines):
        offsets.append(pos)
        pos += len(line) + 1

    def at(offset):
        # Last offset that is <= the target.
        lo, hi = 0, len(offsets) - 1
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if offsets[mid] <= offset:
                lo = mid
            else:
                hi = mid - 1
        return lo, offset - offsets[lo]

    covered = []

    for match in _BLOCK.finditer(text):
        body = match.group(1) if match.group(1) is not None else match.group(2)
        sl, sc = at(match.start())
        el, ec = at(match.end())
        regions.append({
            "kind": "block",
            "start": (sl, sc),
            "end": (el, ec),
            "tex": body,
        })
        covered.append((match.start(), match.end()))

    for match in _INLINE.finditer(text):
        if any(a <= match.start() and match.end() <= b for a, b in covered):
            continue
        body = match.group(1) if match.group(1) is not None else match.group(2)
        sl, sc = at(match.start())
        el, ec = at(match.end())
        # Inline is only valid on one line.
        if sl != el:
            continue
        regions.append({
            "kind": "inline",
            "start": (sl, sc),
            "end": (el, ec),
            "tex": body,
        })

    # Case 3: a line of only inline TeX where any render is multi-line
    # becomes one block for that line.
    by_line = {}
    for region in regions:
        if region["kind"] == "inline":
            by_line.setdefault(region["start"][0], []).append(region)

    merged = [r for r in regions if r["kind"] == "block"]
    for lnum, group in by_line.items():
        line = lines[lnum]
        rest = line
        for region in sorted(group, key=lambda r: r["start"][1], reverse=True):
            rest = rest[:region["start"][1]] + rest[region["end"][1]:]
        only_tex = rest.strip() == ""
        arts = [_render(r["tex"]) for r in group]
        multi = any(len(a) > 1 for a in arts)
        if only_tex and multi:
            start = min(r["start"][1] for r in group)
            end = max(r["end"][1] for r in group)
            merged.append({
                "kind": "block",
                "start": (lnum, start),
                "end": (lnum, end),
                "tex": line[start:end],
                "arts": [row for art in arts for row in art],
            })
        else:
            for region, art in zip(group, arts):
                region["arts"] = art
                merged.append(region)

    for region in merged:
        if "arts" not in region:
            region["arts"] = _render(region["tex"])
        region["id"] = f"{region['start'][0]}:{region['start'][1]}:{region['end'][0]}:{region['end'][1]}"
    return merged


def _apply(bufnr, region):
    """Show the art. Source stays visible for now."""
    _ensure_type()
    arts = region["arts"]
    lnum = region["start"][0] + 1
    prop_ids = []
    if region["kind"] == "inline" and len(arts) == 1:
        # In-place: virtual text at the start column shifts the line.
        prop_id = _fn("prop_add")(lnum, region["start"][1] + 1, {
            "type": "TeXicodeRender",
            "text": arts[0],
            "bufnr": bufnr,
        })
        prop_ids.append(int(prop_id))
    else:
        # Block or multi-line: stack each art line below the source.
        for row in arts:
            prop_id = _fn("prop_add")(lnum, 0, {
                "type": "TeXicodeRender",
                "text": row,
                "text_align": "below",
                "bufnr": bufnr,
            })
            prop_ids.append(int(prop_id))
    return prop_ids


def _clear_region(bufnr, region):
    for prop_id in region.get("prop_ids", []):
        _fn("prop_remove")({
            "id": int(prop_id),
            "bufnr": bufnr,
            "all": 1,
        })
    region["prop_ids"] = []


def _clear_all(bufnr, state):
    for region in state["regions"].values():
        _clear_region(bufnr, region)
    state["regions"] = {}
    state["revealed"] = None


def _show_all(bufnr, state):
    for region in _scan(bufnr):
        region["prop_ids"] = _apply(bufnr, region)
        state["regions"][region["id"]] = region


def _region_at(state, lnum):
    """0-based line. A block matches any of its lines."""
    for region in state["regions"].values():
        if region["start"][0] <= lnum <= region["end"][0]:
            return region
    return None


def _setup_autocmds(bufnr):
    vim.command("augroup texicode")
    vim.command("autocmd!")
    vim.command(
        f"autocmd CursorMoved,CursorMovedI,TextChanged,TextChangedI "
        f"<buffer={bufnr}> python3 texicode_vim.on_cursor()"
    )
    vim.command("augroup END")


def _clear_autocmds():
    vim.command("augroup texicode")
    vim.command("autocmd!")
    vim.command("augroup END")


def toggle():
    bufnr = int(vim.eval('bufnr("%")'))
    state = _buf_state(bufnr)
    if state["enabled"]:
        _clear_all(bufnr, state)
        _clear_autocmds()
        state["enabled"] = False
        print("TeXicode: off")
        return
    _show_all(bufnr, state)
    _setup_autocmds(bufnr)
    state["enabled"] = True
    print(f"TeXicode: on ({len(state['regions'])} regions)")


def on_cursor():
    bufnr = int(vim.eval('bufnr("%")'))
    state = _buf_state(bufnr)
    if not state["enabled"]:
        return
    lnum = int(vim.eval('line(".")')) - 1
    current = _region_at(state, lnum)
    revealed = state["regions"].get(state["revealed"])

    if revealed is current:
        return

    # Left a region: re-scan that area and show it again.
    if revealed is not None:
        _clear_region(bufnr, revealed)
        state["regions"].pop(revealed["id"], None)
        for region in _scan(bufnr):
            # Keep regions that overlap the one we left.
            if not (region["end"][0] < revealed["start"][0]
                    or region["start"][0] > revealed["end"][0]):
                region["prop_ids"] = _apply(bufnr, region)
                state["regions"][region["id"]] = region

    # Entered a region: hide its art so the source can be edited.
    if current is not None:
        _clear_region(bufnr, current)
        state["revealed"] = current["id"]
    else:
        state["revealed"] = None
