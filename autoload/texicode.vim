" autoload/texicode.vim
" Entry points called from the plugin

function! texicode#Toggle() abort
  if !has('python3')
    echoerr 'TeXicode: +python3 is required'
    return
  endif

  " Make sure our pythonx directory is on the Python path
  let l:pythonx = expand('<sfile>:p:h:h') . '/pythonx'
  execute 'python3 import sys'
  execute 'python3 if r"' . l:pythonx . '" not in sys.path: sys.path.insert(0, r"' . l:pythonx . '")'
  execute 'python3 import texicode_vim'
  execute 'python3 texicode_vim.toggle()'
endfunction
