import sys,faulthandler
from PySide6.QtWidgets import QApplication
faulthandler.enable()
def main():
    app=QApplication(sys.argv)
    from aircontrol.ui import Window
    window=Window(); window.show(); return app.exec()
if __name__=='__main__':sys.exit(main())
