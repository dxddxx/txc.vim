# TeXicode Vim Plugin (classic Vim)

Minimal toggle for rendering TeX math expressions as Unicode art using [TeXicode](https://github.com/dxddxx/TeXicode).

## Requirements

- Classic Vim with `+python3`
- TeXicode Python package installed and importable (`pipx install TeXicode` or `pip install TeXicode`)

## Installation

Use a plugin manager:

```vim
" vim-plug
Plug 'dxddxx/txc.vim'
```

Then run `:PlugInstall`.

Or clone manually:

```bash
git clone https://github.com/dxddxx/txc.vim.git ~/.vim/pack/plugins/start/txc.vim
```

## Usage

Place the cursor on a math region (`$...$` or `$$...$$`) and run:

```vim
:TeXicodeToggle
" or
:TXC
```

Running the command again on the same region removes the overlay.

The buffer text is never modified.

## Current limitations (intentional for the first version)

- Only looks for `$...$` / `$$...$$` on the current line
- Shows the rendered result as virtual text *after* the region (`text_align: 'after'`)
- Multi-line renders are truncated to the first line
- No conceal of the original TeX yet

These will be improved as we add proper in-place replacement and the “show original when cursor is on the line” behavior.

## Next steps

- Proper conceal + overlay so the original TeX is hidden
- Multi-line support via text property virtual text (`text_align: 'below'`)
- Cursor-aware restore of original TeX
- Markdown-aware region detection
