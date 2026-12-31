" TeXicode Vim plugin - simple toggle for classic Vim
" Requires +python3 and the TeXicode Python package installed

if exists('g:loaded_texicode')
  finish
endif
let g:loaded_texicode = 1

command! -nargs=0 TeXicodeToggle call texicode#Toggle()
command! -nargs=0 TXC call texicode#Toggle()

" Optional: user can add their own mapping later
" nmap <leader>tr <Plug>(texicode-toggle)
nnoremap <silent> <Plug>(texicode-toggle) :call texicode#Toggle()<CR>
