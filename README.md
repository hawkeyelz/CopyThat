# clipboard TTS - Kokoro Hotkey Reader

Highlight text in clipboard, press a hotkey, Kokoro reads it back.
No copy-paste, no switching apps. Voice cycles through your list.

## Install Dependencies

```bash
# System tools
sudo apt install xdotool xclip libnotify-bin

# Python libs
pip install requests pygame pyperclip
```

## Install the Script

```bash
mkdir -p ~/.local/bin
cp joplin_tts.py ~/.local/bin/joplin_tts.py
chmod +x ~/.local/bin/joplin_tts.py
```

## Add Your Custom Voices

Open `joplin_tts.py` and find the `VOICES` array at the top.
Add your custom voice names exactly as Kokoro knows them:

```python
VOICES = [
    "af_heart",
    "af_bella",
    # ... built-in voices ...
    "your_custom_voice_1",   # add yours here
    "your_custom_voice_2",
]
```

To see what voices Kokoro has available:
```bash
curl http://localhost:7665/v1/voices | python3 -m json.tool
```

## Set Up Hotkeys in KDE

Open: System Settings → Shortcuts → Custom Shortcuts

### Hotkey 1 - Read selected text
- Name: `clipboard TTS Read`
- Trigger: `Ctrl+Alt+R` (or whatever you prefer)
- Action: `python3 ~/.local/bin/joplin_tts.py read`

### Hotkey 2 - Switch voice
- Name: `clipboard TTS Switch Voice`
- Trigger: `Ctrl+Alt+V`
- Action: `python3 ~/.local/bin/joplin_tts.py switch`

## Usage

- **Highlight text** copy or cut text onto the system's clipboard
- **Ctrl+Alt+R** → reads it in current voice
- **Ctrl+Alt+V** → cycles to next voice, plays a sample
- Voice choice is remembered between sessions

## Test from Terminal

```bash
# Test read (highlight some text first)
python3 ~/.local/bin/joplin_tts.py read

# Switch voice
python3 ~/.local/bin/joplin_tts.py switch

# List all voices and see which is active
python3 ~/.local/bin/joplin_tts.py list
```

## Adjust Speed

In `joplin_tts.py` change the `SPEED` value:
```python
SPEED = 1.0   # normal
SPEED = 1.1   # slightly faster (good for proofreading)
SPEED = 0.9   # slightly slower
```
