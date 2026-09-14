#!/usr/bin/env python3
"""
Joplin TTS - Kokoro Hotkey Reader (Wayland compatible)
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

KOKORO_URL = "http://localhost:7665/v1/audio/speech"
MODEL_NAME = "kokoro"
DEFAULT_VOICE = "af_heart"
VOICES = ["af_heart", "af_bella", "af_nicole", "am_adam", "am_michael", "bf_emma"]

if CONFIG_FILE.exists():
    try:
        with open(CONFIG_FILE, "r") as f:
            config_data = json.load(f)
            KOKORO_URL = config_data.get("kokoro_url", KOKORO_URL)
            MODEL_NAME = config_data.get("model", MODEL_NAME)
            DEFAULT_VOICE = config_data.get("default_voice", DEFAULT_VOICE)
            if "voices" in config_data:
                VOICES = config_data["voices"]
    except (json.JSONDecodeError, KeyError):
        pass

# ── Settings ──────────────────────────────────────────────────────────────────
VOICE_FILE  = os.path.expanduser("~/.config/clipboard-tts-voice")
PID_FILE    = os.path.expanduser("~/.config/clipboard-tts.pid")
PAUSE_FILE  = os.path.expanduser("~/.config/clipboard-tts.paused")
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
        try:
            os.unlink(PID_FILE)
        except OSError:
            pass
    clear_pause_state()

def clear_pause_state():
    if os.path.exists(PAUSE_FILE):
        try:
            os.unlink(PAUSE_FILE)
        except OSError:
            pass

def set_pause_state(paused=True):
    if paused:
        os.makedirs(os.path.dirname(PAUSE_FILE), exist_ok=True)
        with open(PAUSE_FILE, "w") as f:
            f.write("1")
    else:
        clear_pause_state()

def is_paused():
    return os.path.exists(PAUSE_FILE)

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
    except OSError:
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

# ── Clipboard (Wayland) ───────────────────────────────────────────────────────

def get_clipboard_text():
    try:
        result = subprocess.run(
            ["wl-paste", "--no-newline"],
            capture_output=True, text=True, check=True
        )
        return result.stdout.strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None

# ── Playback ──────────────────────────────────────────────────────────────────

def stop_playback(notify_user=True):
    pid = get_saved_pid()
    if pid:
        try:
            os.kill(pid, signal.SIGKILL)
        except OSError:
            pass
        clear_pid()
    subprocess.run(["pkill", "-9", "-f", "clipboard_tts.py"], check=False)
    if notify_user:
        notify("Joplin TTS", "Stopped")

def play_file(path):
    """Play an audio file and block until done."""
    try:
        pygame.mixer.init()
        pygame.mixer.music.load(path)
        pygame.mixer.music.play()

        def handle_pause(signum, frame):
            pygame.mixer.music.pause()

        def handle_resume(signum, frame):
            pygame.mixer.music.unpause()

        # Wire up custom signal handlers for pause/resume commands
        signal.signal(signal.SIGUSR1, handle_pause)
        signal.signal(signal.SIGUSR2, handle_resume)

        while pygame.mixer.music.get_busy() or is_paused():
            pygame.time.Clock().tick(10)
    except Exception:
        pass
    finally:
        pygame.mixer.quit()
        clear_pid()

def speak(text, voice):
    if not text:
        notify("Joplin TTS", "Nothing to read")
        clear_pid()
        return

    preview = text[:60] + "..." if len(text) > 60 else text
    notify("Joplin TTS", f"[{voice}] {preview}")

    try:
        response = requests.post(
            KOKORO_URL,
            json={
                "model": MODEL_NAME,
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
        clear_pid()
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
    if is_playing():
        stop_playback(notify_user=False)
        return

    save_pid(os.getpid())

    clipboard = get_clipboard_text()
    if clipboard:
        speak(clipboard, get_current_voice())
    elif os.path.exists(LAST_TMP):
        notify("Joplin TTS", "Replaying last text")
        play_file(LAST_TMP)
    else:
        notify("Joplin TTS", "Nothing to read")
        clear_pid()

def cmd_pause():
    pid = get_saved_pid()
    if not pid or not is_playing():
        notify("Joplin TTS", "Nothing is playing")
        return

    if is_paused():
        os.kill(pid, signal.SIGUSR2)
        set_pause_state(False)
        notify("Joplin TTS", "Resumed")
    else:
        set_pause_state(True)
        os.kill(pid, signal.SIGUSR1)
        notify("Joplin TTS", "Paused")

def cmd_stop():
    stop_playback(notify_user=True)

def cmd_switch():
    voice = next_voice()
    notify("Joplin TTS", f"Voice: {voice}")
    save_pid(os.getpid())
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
    elif command == "pause":
        cmd_pause()
    elif command == "stop":
        cmd_stop()
    elif command == "switch":
        cmd_switch()
    elif command == "list":
        cmd_list()
    else:
        print(f"Unknown command: {command}")
        sys.exit(1)
