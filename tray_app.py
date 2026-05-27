import sys
from PySide6.QtWidgets import QApplication, QSystemTrayIcon, QMenu
from PySide6.QtGui import QIcon, QAction, QStyle

def main():
    # 1. Initialize the Qt Application Context
    app = QApplication(sys.argv)
    
    # This prevents the app from shutting down if we close a settings window later
    app.setQuitOnLastWindowClosed(False)

    # 2. Create the System Tray Icon
    tray_icon = QSystemTrayIcon()
    
    # Use a built-in standard Qt icon (a computer icon) just for this test
    standard_icon = app.style().standardIcon(QStyle.StandardPixmap.SP_ComputerIcon)
    tray_icon.setIcon(standard_icon)
    tray_icon.setToolTip("Joplin TTS Reader")

    # 3. Create the Right-Click Context Menu
    menu = QMenu()
    
    # Add a placeholder action
    status_action = QAction("Joplin TTS: Ready", menu)
    status_action.setEnabled(False) # Make it look like a label
    menu.addAction(status_action)
    
    menu.addSeparator()

    # Add a functional Exit action
    exit_action = QAction("Exit", menu)
    exit_action.triggered.connect(app.quit)
    menu.addAction(exit_action)

    # Attach the menu to the tray icon
    tray_icon.setContextMenu(menu)

    # 4. Show the Icon and Start the Persistent Event Loop
    tray_icon.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()