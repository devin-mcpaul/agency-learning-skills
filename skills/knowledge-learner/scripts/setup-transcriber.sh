#!/bin/bash
# ─────────────────────────────────────────────────────────────────────
# Auto-Transcription Setup Script
# Run this ONCE on your Mac to set up automatic transcription.
# After this, any video/audio dropped into a learner's courses/ folder
# will be transcribed automatically — no manual steps ever again.
# ─────────────────────────────────────────────────────────────────────

set -e

echo "================================================"
echo "  Agency Auto-Transcription Setup"
echo "================================================"
echo ""

# Determine the Agency root (where this script lives)
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
AGENCY_ROOT="$(cd "$SCRIPT_DIR/../../.." && pwd)"

# Verify we're in the right place
if [ ! -f "$AGENCY_ROOT/CLAUDE.md" ]; then
    echo "Error: Can't find Agency root. Run this script from inside the Agency folder."
    echo "Expected to find CLAUDE.md at: $AGENCY_ROOT/CLAUDE.md"
    exit 1
fi

echo "Agency root: $AGENCY_ROOT"
echo ""

# Step 1: Install dependencies
echo "[1/3] Installing dependencies..."

# Install ffmpeg via Homebrew (required by Whisper to extract audio from video)
if ! command -v ffmpeg &> /dev/null; then
    echo "  Installing ffmpeg..."
    if command -v brew &> /dev/null; then
        brew install ffmpeg 2>&1 | tail -3
    else
        echo "  Error: Homebrew not found. Install ffmpeg manually: https://ffmpeg.org"
        exit 1
    fi
    echo "  ✓ ffmpeg installed"
else
    echo "  ✓ ffmpeg already installed"
fi

# Install Python packages
pip3 install --break-system-packages openai-whisper watchdog 2>&1 | tail -5
echo "  ✓ Python dependencies installed"
echo ""

# Step 2: Pre-download the Whisper model so first transcription is fast
echo "[2/3] Pre-downloading Whisper base.en model..."
python3 -c "
import whisper
print('  Downloading model...')
model = whisper.load_model('base.en')
print('  ✓ Model downloaded and cached')
"
echo ""

# Step 3: Create macOS LaunchAgent for auto-start on login
echo "[3/3] Setting up auto-start on login..."

PLIST_NAME="com.agency.transcribe-watcher"
PLIST_PATH="$HOME/Library/LaunchAgents/${PLIST_NAME}.plist"
WATCHER_SCRIPT="$SCRIPT_DIR/transcribe-watcher.py"
LOG_DIR="$HOME/Library/Logs/Agency"
PYTHON_PATH=$(which python3)

mkdir -p "$HOME/Library/LaunchAgents"
mkdir -p "$LOG_DIR"

cat > "$PLIST_PATH" << PLISTEOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>${PLIST_NAME}</string>
    <key>ProgramArguments</key>
    <array>
        <string>${PYTHON_PATH}</string>
        <string>${WATCHER_SCRIPT}</string>
        <string>${AGENCY_ROOT}</string>
    </array>
    <key>RunAtLoad</key>
    <true/>
    <key>KeepAlive</key>
    <true/>
    <key>StandardOutPath</key>
    <string>${LOG_DIR}/transcribe-watcher.log</string>
    <key>StandardErrorPath</key>
    <string>${LOG_DIR}/transcribe-watcher-error.log</string>
    <key>WorkingDirectory</key>
    <string>${AGENCY_ROOT}</string>
</dict>
</plist>
PLISTEOF

# Load the agent (starts it now and on every future login)
launchctl unload "$PLIST_PATH" 2>/dev/null || true
launchctl load "$PLIST_PATH"

echo "  ✓ LaunchAgent created and started"
echo ""
echo "================================================"
echo "  Setup Complete!"
echo "================================================"
echo ""
echo "The auto-transcriber is now running in the background."
echo "It will:"
echo "  • Start automatically when you log in"
echo "  • Watch all learner courses/ folders for new media files"
echo "  • Transcribe them with Whisper and save to transcripts/"
echo ""
echo "Logs: $LOG_DIR/transcribe-watcher.log"
echo ""
echo "To stop:    launchctl unload $PLIST_PATH"
echo "To restart: launchctl unload $PLIST_PATH && launchctl load $PLIST_PATH"
echo "To remove:  launchctl unload $PLIST_PATH && rm $PLIST_PATH"
echo ""
echo "Drop a video into any learner's courses/ folder to test it!"
