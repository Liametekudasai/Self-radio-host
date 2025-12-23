"""
Main entry point for the Network Camera Scanner application.
"""

from app.gui import CameraScannerGUI

if __name__ == "__main__":
    app = CameraScannerGUI()
    app.run()
