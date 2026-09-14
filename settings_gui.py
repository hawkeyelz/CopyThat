import sys
import json
import os
import requests
from PySide6.QtWidgets import QWidget, QLabel, QLineEdit, QComboBox, QPushButton, QVBoxLayout, QHBoxLayout, QFormLayout

class SettingsWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.CONFIG_FILE = "config.json"
        self.init_ui()
        self.load_settings()

    def init_ui(self):
        self.setWindowTitle("Copy-That Configuration")
        self.setFixedSize(400, 250)  # Expanded height slightly for the extra row

        main_layout = QVBoxLayout()
        form_layout = QFormLayout()
        form_layout.setLabelAlignment(sys.modules['PySide6.QtCore'].Qt.AlignmentFlag.AlignLeft)

        # 1. Kokoro Base URL Row
        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("http://localhost")
        form_layout.addRow("Kokoro Base URL:", self.url_input)

        # 2. Kokoro Port Row
        self.port_input = QLineEdit()
        self.port_input.setPlaceholderText("8880")
        form_layout.addRow("Kokoro Port:", self.port_input)

        # 3. Default Voice Selection Row
        self.voice_dropdown = QComboBox()
        form_layout.addRow("Default Voice:", self.voice_dropdown)

        main_layout.addLayout(form_layout)

        # Action Buttons
        button_layout = QHBoxLayout()
        self.save_button = QPushButton("Save Settings")
        self.cancel_button = QPushButton("Cancel")
        
        button_layout.addWidget(self.save_button)
        button_layout.addWidget(self.cancel_button)
        
        main_layout.addLayout(button_layout)
        self.setLayout(main_layout)

        self.cancel_button.clicked.connect(self.close)
        self.save_button.clicked.connect(self.save_settings)

    def fetch_live_voices(self, base_url, port):
        """Constructs the URL dynamically and queries the backend for active voices."""
        clean_url = base_url.strip().rstrip('/')
        clean_port = port.strip()

        if not clean_url:
            clean_url = "http://localhost"
        if not clean_port:
            clean_port = "7665"
            
        # Dynamically build the endpoint string using the distinct values
        endpoint = f"{clean_url}:{clean_port}/v1/audio/voices"
        print(f"Fetching voices from: {endpoint}")
        
        try:
            response = requests.get(endpoint, timeout=3.0)
            if response.status_code == 200:
                voices_data = response.json()
                
                # Extract the nested list from the 'voices' key
                if isinstance(voices_data, dict) and "voices" in voices_data:
                    return sorted(voices_data["voices"])
                elif isinstance(voices_data, list):
                    return sorted(voices_data)
                elif isinstance(voices_data, dict):
                    return sorted(voices_data.keys())
        except Exception as e:
            print(f"Could not fetch live voices from {endpoint}: {e}")
        
        return ["af_bella", "af_sarah", "am_adam", "am_michael"]

    def load_settings(self):
        """Reads distinct URL and Port keys from config to query the API."""
        base_url = ""
        port = ""
        saved_voice = "af_bella"

        if os.path.exists(self.CONFIG_FILE):
            try:
                with open(self.CONFIG_FILE, 'r') as f:
                    config_data = json.load(f)
                    base_url = config_data.get("KOKORO_URL", "")
                    port = config_data.get("KOKORO_PORT", "")
                    saved_voice = config_data.get("DEFAULT_VOICE", "af_bella")
            except Exception as e:
                print(f"Error reading configuration file: {e}")

        # Populate input text fields
        self.url_input.setText(base_url)
        self.port_input.setText(port)

        # Pull the voices dynamically based on the parsed values
        voice_list = self.fetch_live_voices(base_url, port)
        
        self.voice_dropdown.clear()
        self.voice_dropdown.addItems(voice_list)

        index = self.voice_dropdown.findText(saved_voice)
        if index >= 0:
            self.voice_dropdown.setCurrentIndex(index)

    def save_settings(self):
        """Saves separate URL, Port, and Voice configurations to config.json."""
        current_url = self.url_input.text().strip()
        current_port = self.port_input.text().strip()
        current_voice = self.voice_dropdown.currentText()

        config_data = {}
        if os.path.exists(self.CONFIG_FILE):
            try:
                with open(self.CONFIG_FILE, 'r') as f:
                    config_data = json.load(f)
            except Exception:
                pass

        config_data["KOKORO_URL"] = current_url
        config_data["KOKORO_PORT"] = current_port
        config_data["DEFAULT_VOICE"] = current_voice

        try:
            with open(self.CONFIG_FILE, 'w') as f:
                json.dump(config_data, f, indent=4)
            print("Configuration updated successfully.")
            self.close()
        except Exception as e:
            print(f"Error writing to configuration: {e}")