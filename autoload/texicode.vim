" autoload/texicode.vim

function! texicode#Toggle() abort
  if !has('python3')
    echoerr 'TeXicode: +python3 is required'
    return
  endif
  " pythonx/ is already on sys.path. Reload so a pulled file is the one that runs.
  python3 import importlib
  python3 import texicode_vim
  python3 importlib.reload(texicode_vim)
  python3 texicode_vim.toggle()
endfunction
