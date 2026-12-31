" TeXicode Vim plugin - classic Vim
" Requires +python3. TeXicode is vendored.

if exists('g:loaded_texicode')
  finish
endif
let g:loaded_texicode = 1

command! -nargs=0 TeXicodeToggle call texicode#Toggle()

" Optional: user can add their own mapping later
" nmap <leader>tr <Plug>(texicode-toggle)
nnoremap <silent> <Plug>(texicode-toggle) :call texicode#Toggle()<CR>
