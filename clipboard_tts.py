#!/usr/bin/env python3
"""
Joplin TTS - Kokoro Hotkey Reader

Hotkeys (KDE System Settings > Custom Shortcuts):
  Ctrl+Alt+R → python3 clipboard_tts.py read
    - Playing + new clipboard text → stop current, read new
    - Playing + no new text        → stop
    - Not playing + clipboard text → read it
    - Not playing + no clipboard   → replay last
  Ctrl+Alt+S → python3 clipboard_tts.py stop
    - Hard stop, no questions asked
  Ctrl+Alt+V → python3 clipboard_tts.py switch
    - Cycle to next voice
"""

import subprocess
import os
import sys
import signal
import requests
import pygame
import time
import json
from pathlib import Path

# ── Dynamic Configuration Loading ─────────────────────────────────────────────
SCRIPT_DIR = Path(__file__).resolve().parent
CONFIG_FILE = SCRIPT_DIR / "config.json"

# Set hardcoded fallbacks in case the config file is missing
KOKORO_URL = "http://localhost:7665/v1/audio/speech"
MODEL_NAME = "kokoro"
DEFAULT_VOICE = "af_heart"

if CONFIG_FILE.exists():
    try:
        with open(CONFIG_FILE, "r") as f:
            config_data = json.load(f)
            KOKORO_URL = config_data.get("kokoro_url", KOKORO_URL)
            MODEL_NAME = config_data.get("model", MODEL_NAME)
            DEFAULT_VOICE = config_data.get("default_voice", DEFAULT_VOICE)
    except (json.JSONDecodeError, KeyError):
        pass # Fall back to defaults if JSON is corrupt

# ── Settings ──────────────────────────────────────────────────────────────────
VOICE_FILE  = os.path.expanduser("~/.config/clipboard-tts-voice")
PID_FILE    = os.path.expanduser("~/.config/clipboard-tts.pid")
LAST_TMP    = os.path.expanduser("~/.config/clipboard-tts-last.mp3")
LAST_TEXT   = os.path.expanduser("~/.config/clipboard-tts-last.txt")
SPEED       = 1.0

# ── Voice persistence ─────────────────────────────────────────────────────────

def get_current_voice():
    if os.path.exists(VOICE_FILE):
        with open(VOICE_FILE, "r") as f:
            voice = f.read().strip()
            if voice in VOICES:
                return voice
    return DEFAULT_VOICE

def save_voice(voice):
    os.makedirs(os.path.dirname(VOICE_FILE), exist_ok=True)
    with open(VOICE_FILE, "w") as f:
        f.write(voice)

def next_voice():
    current = get_current_voice()
    idx = VOICES.index(current) if current in VOICES else 0
    new_voice = VOICES[(idx + 1) % len(VOICES)]
    save_voice(new_voice)
    return new_voice

# ── PID tracking ──────────────────────────────────────────────────────────────

def save_pid(pid):
    os.makedirs(os.path.dirname(PID_FILE), exist_ok=True)
    with open(PID_FILE, "w") as f:
        f.write(str(pid))

def clear_pid():
    if os.path.exists(PID_FILE):
        os.unlink(PID_FILE)

def get_saved_pid():
    if os.path.exists(PID_FILE):
        with open(PID_FILE, "r") as f:
            try:
                return int(f.read().strip())
            except ValueError:
                return None
    return None

def is_playing():
    pid = get_saved_pid()
    if pid is None:
        return False
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        clear_pid()
        return False

# ── Last text tracking ────────────────────────────────────────────────────────

def save_last_text(text):
    with open(LAST_TEXT, "w") as f:
        f.write(text)

def get_last_text():
    if os.path.exists(LAST_TEXT):
        with open(LAST_TEXT, "r") as f:
            return f.read().strip()
    return None

# ── Clipboard ─────────────────────────────────────────────────────────────────

def get_clipboard_text():
    try:
        result = subprocess.run(
            ["xclip", "-selection", "clipboard", "-o"],
            capture_output=True, text=True, check=True
        )
        return result.stdout.strip()
    except subprocess.CalledProcessError:
        return None

# ── Playback ──────────────────────────────────────────────────────────────────

def stop_playback(notify_user=True):
    pid = get_saved_pid()
    if pid:
        try:
            os.kill(pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
        clear_pid()
    if notify_user:
        notify("Joplin TTS", "Stopped")

def play_file(path):
    """Play an audio file and block until done."""
    save_pid(os.getpid())
    try:
        pygame.mixer.init()
        pygame.mixer.music.load(path)
        pygame.mixer.music.play()
        while pygame.mixer.music.get_busy():
            time.sleep(0.1)
    except Exception:
        pass
    finally:
        pygame.mixer.quit()
        clear_pid()

def speak(text, voice):
    if not text:
        notify("Joplin TTS", "Nothing to read")
        return

    preview = text[:60] + "..." if len(text) > 60 else text
    notify("Joplin TTS", f"[{voice}] {preview}")

    try:
        response = requests.post(
            KOKORO_URL,
            json={
                "model": "kokoro",
                "input": text,
                "voice": voice,
                "speed": SPEED,
                "response_format": "mp3",
            },
            timeout=60,
        )
        response.raise_for_status()
    except requests.exceptions.RequestException as e:
        notify("Joplin TTS Error", str(e))
        return

    os.makedirs(os.path.dirname(LAST_TMP), exist_ok=True)
    with open(LAST_TMP, "wb") as f:
        f.write(response.content)

    save_last_text(text)
    play_file(LAST_TMP)

# ── Notification ──────────────────────────────────────────────────────────────

def notify(title, message):
    subprocess.run(["notify-send", title, message], check=False)

# ── Commands ──────────────────────────────────────────────────────────────────

def cmd_read():
    clipboard = get_clipboard_text()
    last      = get_last_text()
    playing   = is_playing()

    if playing:
        stop_playback(notify_user=False)
        if clipboard and clipboard != last:
            # New text on clipboard — stop and read it
            speak(clipboard, get_current_voice())
        else:
            # Nothing new — just stop
            notify("Joplin TTS", "Stopped")
        return

    # Not playing
    if clipboard:
        speak(clipboard, get_current_voice())
    elif os.path.exists(LAST_TMP):
        notify("Joplin TTS", "Replaying last text")
        play_file(LAST_TMP)
    else:
        notify("Joplin TTS", "Nothing to read")

def cmd_stop():
    """Hard stop — Ctrl+Alt+S"""
    if is_playing():
        stop_playback(notify_user=True)
    else:
        notify("Joplin TTS", "Nothing playing")

def cmd_switch():
    voice = next_voice()
    notify("Joplin TTS", f"Voice: {voice}")
    speak(f"Switched to {voice.replace('_', ' ')}", voice)

def cmd_list():
    current = get_current_voice()
    print("Available voices:")
    for v in VOICES:
        marker = " ◄ current" if v == current else ""
        print(f"  {v}{marker}")

# ── Main ──────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else "read"

    if command == "read":
        cmd_read()
    elif command == "stop":
        cmd_stop()
    elif command == "switch":
        cmd_switch()
    elif command == "list":
        cmd_list()
    else:
        print(f"Unknown command: {command}")
        sys.exit(1)
