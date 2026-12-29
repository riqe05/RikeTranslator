"""O Tkinter dá a cada função um nome tirado do endereço dela na memória. Quando uma janela fecha, o endereço pode ser
reaproveitado, e um timer antigo chama a função nova por engano (um "fechar" ou "enviar" que ninguém pediu).
Aqui cada função ganha um número que nunca se repete; o timer antigo simplesmente não encontra nada."""
import itertools
import tkinter

_numbers = itertools.count(1)


def _register(self, func, subst=None, needcleanup=1):
    call = tkinter.CallWrapper(func, subst, self).__call__
    name = f"rike{next(_numbers)}{getattr(func, '__name__', '')}"
    self.tk.createcommand(name, call)
    if needcleanup:
        if self._tclCommands is None:
            self._tclCommands = []
        self._tclCommands.append(name)
    return name


tkinter.Misc._register = tkinter.Misc.register = _register
