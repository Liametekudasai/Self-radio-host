# 🎵 Self Radio Host

A comprehensive web-based radio station management system built with React.js frontend and Python backend. Perfect for Raspberry Pi deployment to create your own personal radio station with FM transmission capabilities.

## ✨ Features

### 🎧 Now Playing Dashboard
- Beautiful audio player with real-time controls
- Live queue management with drag-and-drop reordering
- Volume control and playback visualization
- Song progress tracking and time display

### 📁 File Manager
- Drag-and-drop music file upload
- Comprehensive music library browser
- Playlist creation and management
- Search and filter functionality
- Grid and list view modes

### ⚙️ Settings Panel
- Radio station name configuration
- Audio settings and volume control
- Text-to-Speech (TTS) integration with Piper engine
- Announcement management
- FM transmitter controls (Raspberry Pi only)
- System status monitoring

### 📻 FM Transmission (Raspberry Pi)
- Real FM radio transmission on any frequency
- Professional RDS (Radio Data System) support
- Station identification and scrolling text
- Legal compliance and power control
- Automatic sudo permission handling

### 🔄 Real-time Features
- WebSocket-powered live updates
- Instant queue synchronization
- Real-time playback status
- Live announcement broadcasting
- FM transmission status monitoring

### 🤖 TTS Integration
- Piper TTS engine for professional announcements
- Customizable announcement scheduling
- Voice model support
- Automatic station identification

## 🛠️ Technical Stack

### Frontend
- **React.js** with TypeScript
- **Tailwind CSS** for styling
- **Socket.io** for real-time communication
- **Lucide React** for icons
- **Vite** for development and building

### Backend
- **Python** with Flask
- **Socket.io** for WebSocket communication
- **SQLite** for music library database
- **Pygame** for audio playback
- **Piper TTS** for announcements
- **PiFmRds** for FM transmission

## 🚀 Quick Start

### Prerequisites
- Raspberry Pi (recommended for FM transmission) or any Linux system
- Python 3.8+
- Node.js 16+
- Git

### One-Command Installation

```bash
git clone <repository-url>
cd self-radio-host
chmod +x complete_setup.sh
./complete_setup.sh
```

That's it! The complete setup script will:
- ✅ Install all system dependencies
- ✅ Set up Python and Node.js environments
- ✅ Install FM transmitter (on Raspberry Pi)
- ✅ Configure all permissions and services
- ✅ Create utility scripts
- ✅ Test everything

### Start Your Radio Station

```bash
./start.sh
```

Access your radio station at: `http://your-ip:3000`

## 📖 What the Setup Script Does

### System Setup
- Updates all system packages
- Installs Python, Node.js, and build tools
- Configures audio libraries and dependencies
- Sets up firewall rules

### Application Setup
- Creates Python virtual environment
- Installs all Python and Node.js packages
- Builds the frontend application
- Creates all necessary directories

### FM Transmitter (Raspberry Pi only)
- Downloads and compiles PiFmRds
- Creates setuid wrapper for security
- Configures sudo permissions
- Handles legal compliance notice

### System Integration
- Creates systemd services for auto-startup
- Configures proper permissions
- Creates utility scripts (start.sh, stop.sh, test_fm.sh)
- Tests everything to ensure it works

## 🎵 Usage Guide

### Adding Music
1. Copy music files to the `music/` directory, or
2. Use the web interface drag-and-drop upload
3. Supported formats: MP3, WAV, OGG, M4A

### Creating Playlists
1. Go to File Manager in the web interface
2. Select songs and create playlists
3. Use playlists in the Now Playing dashboard

### FM Transmission (Raspberry Pi)
1. Go to Settings in the web interface
2. Configure your FM frequency (87.5-108.0 MHz)
3. Click "Start FM Transmission"
4. Tune your radio to the selected frequency
5. **⚠️ Check local regulations before transmitting!**

### TTS Announcements
1. Enable TTS in Settings
2. Add custom announcements
3. Announcements will play automatically between songs

### Remote Access
- Access from any device on your network
- Use your Raspberry Pi's IP address
- Default ports: 3000 (frontend), 5000 (backend)

## 🔧 Management Commands

### Service Control
```bash
# Start services
./start.sh

# Stop services
./stop.sh

# Enable auto-startup on boot
sudo systemctl enable radio-backend radio-frontend

# View logs
sudo journalctl -u radio-backend -f
sudo journalctl -u radio-frontend -f
```

### FM Transmitter Testing (Raspberry Pi)
```bash
# Test FM transmission
./test_fm.sh

# Check FM diagnostic info
curl http://localhost:5000/api/fm/diagnostic
```

### Manual Service Control
```bash
# Restart services
sudo systemctl restart radio-backend radio-frontend

# Check service status
systemctl status radio-backend
systemctl status radio-frontend
```

## 🔧 Configuration

### Settings File (`settings.json`)
```json
{
  "radioName": "RadioLiro",
  "streamingPort": 8080,
  "volume": 70,
  "autoPlayNext": true,
  "ttsEnabled": true,
  "ttsVolume": 80
}
```

### Announcements (`announcements.json`)
```json
[
  {
    "id": "1",
    "text": "Welcome to RadioLiro, your personal radio station!",
    "enabled": true
  }
]
```

## 🛠️ Advanced Configuration

### Custom Voice Models (TTS)
Download additional Piper TTS voices:
```bash
cd tts/
wget https://huggingface.co/rhasspy/piper-voices/resolve/v1.0.0/en/en_US/amy/medium/en_US-amy-medium.onnx
```

### Audio Configuration (Raspberry Pi)
Force audio through 3.5mm jack:
```bash
sudo raspi-config
# Advanced Options -> Audio -> Force 3.5mm
```

### Firewall Configuration
```bash
# Allow additional ports
sudo ufw allow 8080/tcp  # Streaming
sudo ufw allow 3000/tcp  # Frontend
sudo ufw allow 5000/tcp  # Backend
```

## 🐛 Troubleshooting

### Common Issues

**Services won't start:**
```bash
# Check logs
sudo journalctl -u radio-backend -f
sudo journalctl -u radio-frontend -f

# Restart services
sudo systemctl restart radio-backend radio-frontend
```

**FM transmission not working:**
```bash
# Test FM transmitter
./test_fm.sh

# Check diagnostic info
curl http://localhost:5000/api/fm/diagnostic

# Verify permissions
ls -la /usr/local/bin/pifm_wrapper
```

**Frontend not accessible:**
```bash
# Check if frontend is running
systemctl status radio-frontend

# Check firewall
sudo ufw status

# Test locally
curl http://localhost:3000
```

**Audio not playing:**
```bash
# Check audio system
aplay -l

# Install additional audio packages
sudo apt install alsa-utils pulseaudio

# Test audio output
speaker-test -t wav
```

### Log Files
- Backend logs: `sudo journalctl -u radio-backend -f`
- Frontend logs: `sudo journalctl -u radio-frontend -f`
- Application logs: `logs/radio-backend.log`

### Reset to Defaults
```bash
# Stop services
./stop.sh

# Remove configuration files
rm -f settings.json announcements.json

# Restart services
./start.sh
```

## 🎨 Customization

### Radio Station Branding
- Change radio name in Settings panel
- Replace logo in `public/radio-icon.svg`
- Customize announcements and jingles

### Themes and Styling
- Modify `src/index.css` for custom colors
- Update Tailwind configuration in `tailwind.config.js`
- Add custom CSS classes for components

### Additional Features
- Add more audio effects
- Integrate with streaming services
- Add listener statistics
- Implement user authentication

## 📝 API Documentation

### REST Endpoints
- `GET /api/status` - Get current radio status
- `GET /api/songs` - Get music library
- `GET /api/playlists` - Get all playlists
- `POST /api/upload` - Upload music file
- `GET/POST /api/settings` - Get/update settings
- `GET /api/fm/status` - Get FM transmitter status
- `POST /api/fm/start` - Start FM transmission
- `POST /api/fm/stop` - Stop FM transmission
- `GET /api/fm/diagnostic` - Get FM diagnostic info

### WebSocket Events

**Client to Server:**
- `play_song` - Start playing a song
- `toggle_playback` - Play/pause toggle
- `skip_next` - Skip to next song
- `add_to_queue` - Add song to queue

**Server to Client:**
- `song_changed` - Current song updated
- `playback_state` - Play/pause state changed
- `queue_updated` - Queue modified
- `time_update` - Playback position update
- `fm_status_update` - FM transmission status changed

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## ⚠️ Legal Notice

**FM Transmission:** This software includes FM transmission capabilities for educational and personal use only. Users are responsible for:
- Checking local regulations before transmitting
- Ensuring compliance with broadcasting laws
- Using appropriate power levels
- Avoiding interference with licensed stations

## 🙏 Acknowledgments

- **Piper TTS** - High-quality text-to-speech
- **PiFmRds** - FM transmission for Raspberry Pi
- **React.js** - Modern web framework
- **Flask** - Python web framework
- **Raspberry Pi Foundation** - Affordable computing platform

## 📞 Support

For support and questions:
- Create an issue on GitHub
- Check the troubleshooting section
- Review the logs for error messages

---

**Enjoy your personal radio station! 🎵📻**