# Start the app: python main.py   (run it from the project folder)

import sys

from PyQt6.QtWidgets import QApplication

from ui.mainWindow import MainWindow


def main():
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    window.startUp()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
