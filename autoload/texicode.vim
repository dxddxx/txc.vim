" autoload/texicode.vim

function! texicode#Toggle() abort
  if !has('python3')
    echoerr 'TeXicode: +python3 is required'
    return
  endif
  " Reload so a :PlugUpdate is picked up. Enabled state lives in a buffer
  " variable, so reloading does not make toggle think it is off.
  python3 import importlib
  python3 import texicode_vim
  python3 importlib.reload(texicode_vim)
  python3 texicode_vim.toggle()
endfunction
