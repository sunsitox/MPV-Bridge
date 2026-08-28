"""
Punto de entrada. Arma Vista + Controlador y arranca el loop.
"""
from view import MPVView
from controller import MPVController

def main():
    view = MPVView()
    MPVController(view)
    view.mainloop()

if __name__ == "__main__":
    main()