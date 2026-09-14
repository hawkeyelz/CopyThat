import sys
from PySide6.QtWidgets import QApplication, QSystemTrayIcon, QMenu, QStyle
from PySide6.QtGui import QIcon, QAction

# Import our modular settings window class
from settings_gui import SettingsWindow

class CopyThatTrayApp:
    def __init__(self, app_context):
        self.app = app_context
        self.settings_window = None  # Holds the persistent window instance
        self.init_tray()

    def init_tray(self):
        # 1. Create the System Tray Icon
        self.tray_icon = QSystemTrayIcon()
        
        # Use a built-in standard Qt icon for now
        standard_icon = self.app.style().standardIcon(QStyle.StandardPixmap.SP_ComputerIcon)
        self.tray_icon.setIcon(standard_icon)
        self.tray_icon.setToolTip("Copy-That")

        # 2. Create the Right-Click Context Menu
        menu = QMenu()
        
        status_action = QAction("Copy-That: Ready", menu)
        status_action.setEnabled(False)
        menu.addAction(status_action)
        
        menu.addSeparator()

        # Connect the Settings action to our handler method
        settings_action = QAction("Settings...", menu)
        settings_action.triggered.connect(self.show_settings)
        menu.addAction(settings_action)

        # Connect the Exit action to shut down the app context cleanly
        exit_action = QAction("Exit", menu)
        exit_action.triggered.connect(self.app.quit)
        menu.addAction(exit_action)

        # Attach the menu and display the tray icon
        self.tray_icon.setContextMenu(menu)
        self.tray_icon.show()

    def show_settings(self):
        # Only create the window if it doesn't exist yet, preventing duplicates
        if not self.settings_window:
            self.settings_window = SettingsWindow()
        
        self.settings_window.show()
        self.settings_window.raise_()  # Bring to front if obscured
        self.settings_window.activateWindow()  # Focus the window

def main():
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)

    # Initialize our application structure
    tray_app = CopyThatTrayApp(app)

    sys.exit(app.exec())

if __name__ == "__main__":
    main()