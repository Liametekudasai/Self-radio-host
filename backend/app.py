import os
import sys
import json
import time
import threading
import sqlite3
import logging
from datetime import datetime
from pathlib import Path

# Add the project root to Python path
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)

# Setup logging first
LOGS_DIR = os.path.join(PROJECT_ROOT, "logs")
os.makedirs(LOGS_DIR, exist_ok=True)

log_file = os.path.join(LOGS_DIR, 'radio-backend.log')
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_file),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Import Flask components
try:
    from flask import Flask, request, jsonify
    from flask_cors import CORS
    from flask_socketio import SocketIO, emit
    logger.info("Flask components imported successfully")
except ImportError as e:
    logger.error(f"Failed to import Flask components: {e}")
    sys.exit(1)

# Create Flask app
app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-here'
app.config['MAX_CONTENT_LENGTH'] = 100 * 1024 * 1024  # 100MB max file size
CORS(app, origins="*")

# Create SocketIO with minimal configuration
try:
    socketio = SocketIO(app, cors_allowed_origins="*", logger=False, engineio_logger=False)
    logger.info("SocketIO initialized successfully")
except Exception as e:
    logger.error(f"Failed to initialize SocketIO: {e}")
    sys.exit(1)

# Configuration paths
MUSIC_DIR = os.path.join(PROJECT_ROOT, "music")
DATABASE_PATH = os.path.join(PROJECT_ROOT, "radio.db")
SETTINGS_PATH = os.path.join(PROJECT_ROOT, "settings.json")
ANNOUNCEMENTS_PATH = os.path.join(PROJECT_ROOT, "announcements.json")

# Create directories
os.makedirs(MUSIC_DIR, exist_ok=True)

# Default settings
DEFAULT_SETTINGS = {
    "radioName": "RadioLiro",
    "streamingPort": 8080,
    "volume": 70,
    "autoPlayNext": True,
    "ttsEnabled": True,
    "ttsVolume": 80
}

# Global state
current_song = None
is_playing = False
queue = []
current_time = 0
settings = DEFAULT_SETTINGS.copy()

# FM Transmitter Integration
FM_AVAILABLE = False
fm_transmitter = None
audio_streamer = None

def initialize_fm_transmitter():
    """Initialize FM transmitter with proper error handling"""
    global FM_AVAILABLE, fm_transmitter, audio_streamer
    
    try:
        # Import the FM transmitter module
        from fm_transmitter import FMTransmitter
        from audio_streaming import AudioStreamer
        
        # Create FM transmitter instance
        fm_transmitter = FMTransmitter(frequency=87.6)
        
        # Check if it's available
        FM_AVAILABLE = fm_transmitter.is_available()
        
        if FM_AVAILABLE:
            logger.info(f"FM transmitter available: {fm_transmitter.pifm_cmd}")
            
            # Initialize audio streamer
            audio_streamer = AudioStreamer(fm_transmitter)
            logger.info("Audio streamer initialized")
        else:
            logger.warning("FM transmitter executable not found")
                    
    except ImportError as e:
        FM_AVAILABLE = False
        fm_transmitter = None
        audio_streamer = None
        logger.warning(f"FM transmitter module not available: {e}")
    except Exception as e:
        FM_AVAILABLE = False
        fm_transmitter = None
        audio_streamer = None
        logger.error(f"FM transmitter initialization error: {e}")

class RadioManager:
    def __init__(self):
        self.setup_directories()
        self.init_database()
        self.load_settings()
        self.load_announcements()
        logger.info("RadioManager initialized")
        
    def setup_directories(self):
        """Create necessary directories"""
        os.makedirs(MUSIC_DIR, exist_ok=True)
        os.makedirs(LOGS_DIR, exist_ok=True)
        logger.info(f"Directories created: {MUSIC_DIR}, {LOGS_DIR}")
        
    def init_database(self):
        """Initialize SQLite database for music library"""
        try:
            conn = sqlite3.connect(DATABASE_PATH)
            cursor = conn.cursor()
            
            # Songs table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS songs (
                    id TEXT PRIMARY KEY,
                    filename TEXT NOT NULL,
                    title TEXT NOT NULL,
                    artist TEXT NOT NULL,
                    duration INTEGER NOT NULL,
                    path TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Playlists table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS playlists (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Playlist songs table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS playlist_songs (
                    playlist_id TEXT,
                    song_id TEXT,
                    position INTEGER,
                    FOREIGN KEY (playlist_id) REFERENCES playlists (id),
                    FOREIGN KEY (song_id) REFERENCES songs (id)
                )
            ''')
            
            conn.commit()
            conn.close()
            logger.info("Database initialized successfully")
        except Exception as e:
            logger.error(f"Database initialization failed: {e}")
            
    def load_settings(self):
        """Load settings from file"""
        global settings
        try:
            if os.path.exists(SETTINGS_PATH):
                with open(SETTINGS_PATH, 'r') as f:
                    loaded_settings = json.load(f)
                    settings.update(loaded_settings)
                    logger.info("Settings loaded successfully")
            else:
                self.save_settings()
                logger.info("Settings file not found, created with defaults")
        except Exception as e:
            logger.error(f"Failed to load settings: {e}")
            
    def save_settings(self):
        """Save settings to file"""
        try:
            with open(SETTINGS_PATH, 'w') as f:
                json.dump(settings, f, indent=2)
                logger.info("Settings saved successfully")
        except Exception as e:
            logger.error(f"Failed to save settings: {e}")
            
    def load_announcements(self):
        """Load announcements from file"""
        try:
            if os.path.exists(ANNOUNCEMENTS_PATH):
                with open(ANNOUNCEMENTS_PATH, 'r') as f:
                    return json.load(f)
            else:
                default_announcements = [
                    {
                        "id": "1",
                        "text": "Welcome to RadioLiro, your personal radio station!",
                        "enabled": True
                    },
                    {
                        "id": "2", 
                        "text": "You are listening to the best music selection.",
                        "enabled": True
                    }
                ]
                self.save_announcements(default_announcements)
                logger.info("Announcements file created with defaults")
                return default_announcements
        except Exception as e:
            logger.error(f"Failed to load announcements: {e}")
            return []
            
    def save_announcements(self, announcements):
        """Save announcements to file"""
        try:
            with open(ANNOUNCEMENTS_PATH, 'w') as f:
                json.dump(announcements, f, indent=2)
                logger.info("Announcements saved successfully")
        except Exception as e:
            logger.error(f"Failed to save announcements: {e}")

# Initialize radio manager
logger.info("Initializing RadioManager...")
radio_manager = RadioManager()

# Initialize FM transmitter after radio manager
logger.info("Initializing FM transmitter...")
initialize_fm_transmitter()

# API Routes with proper error handling
@app.route('/api/status', methods=['GET'])
def get_status():
    """Get current radio status"""
    try:
        return jsonify({
            'currentSong': current_song,
            'isPlaying': is_playing,
            'queue': queue,
            'currentTime': current_time,
            'settings': settings
        })
    except Exception as e:
        logger.error(f"Error in get_status: {e}")
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/api/songs', methods=['GET'])
def get_songs():
    """Get all songs from database"""
    try:
        conn = sqlite3.connect(DATABASE_PATH)
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM songs ORDER BY title')
        songs = []
        for row in cursor.fetchall():
            songs.append({
                'id': row[0],
                'filename': row[1],
                'title': row[2],
                'artist': row[3],
                'duration': row[4],
                'path': row[5]
            })
        
        conn.close()
        return jsonify(songs)
    except Exception as e:
        logger.error(f"Failed to get songs: {e}")
        return jsonify([])

@app.route('/api/playlists', methods=['GET'])
def get_playlists():
    """Get all playlists"""
    try:
        conn = sqlite3.connect(DATABASE_PATH)
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM playlists ORDER BY name')
        playlists = []
        for row in cursor.fetchall():
            playlist_id = row[0]
            
            # Get songs for this playlist
            cursor.execute('''
                SELECT s.* FROM songs s
                JOIN playlist_songs ps ON s.id = ps.song_id
                WHERE ps.playlist_id = ?
                ORDER BY ps.position
            ''', (playlist_id,))
            
            songs = []
            for song_row in cursor.fetchall():
                songs.append({
                    'id': song_row[0],
                    'filename': song_row[1],
                    'title': song_row[2],
                    'artist': song_row[3],
                    'duration': song_row[4],
                    'path': song_row[5]
                })
            
            playlists.append({
                'id': row[0],
                'name': row[1],
                'songs': songs,
                'createdAt': row[2],
                'updatedAt': row[3]
            })
        
        conn.close()
        return jsonify(playlists)
    except Exception as e:
        logger.error(f"Failed to get playlists: {e}")
        return jsonify([])

@app.route('/api/upload', methods=['POST'])
def upload_music():
    """Handle music file upload"""
    try:
        logger.info("Processing file upload request")
        
        if 'file' not in request.files:
            logger.error("No file in request")
            return jsonify({'error': 'No file provided'}), 400
        
        file = request.files['file']
        if file.filename == '':
            logger.error("Empty filename")
            return jsonify({'error': 'No file selected'}), 400
        
        # Validate file type
        allowed_extensions = {'.mp3', '.wav', '.ogg', '.m4a', '.flac'}
        file_ext = os.path.splitext(file.filename)[1].lower()
        
        if file_ext not in allowed_extensions:
            logger.error(f"Invalid file type: {file_ext}")
            return jsonify({'error': f'File type {file_ext} not supported'}), 400
        
        # Save file to music directory
        filename = file.filename
        filepath = os.path.join(MUSIC_DIR, filename)
        
        # Check if file already exists
        if os.path.exists(filepath):
            # Generate unique filename
            base, ext = os.path.splitext(filename)
            counter = 1
            while os.path.exists(filepath):
                filename = f"{base}_{counter}{ext}"
                filepath = os.path.join(MUSIC_DIR, filename)
                counter += 1
        
        logger.info(f"Saving file to: {filepath}")
        file.save(filepath)
        
        # Verify file was saved
        if not os.path.exists(filepath):
            logger.error("File was not saved successfully")
            return jsonify({'error': 'Failed to save file'}), 500
        
        file_size = os.path.getsize(filepath)
        logger.info(f"File saved successfully: {filename} ({file_size} bytes)")
        
        # Extract metadata (basic implementation)
        title = os.path.splitext(filename)[0]
        artist = "Unknown Artist"
        duration = 180  # Default duration - in production, use mutagen to get real duration
        
        # Try to extract metadata with mutagen if available
        try:
            from mutagen import File
            audio_file = File(filepath)
            if audio_file:
                if hasattr(audio_file, 'info') and hasattr(audio_file.info, 'length'):
                    duration = int(audio_file.info.length)
                
                # Try to get title and artist from tags
                if 'TIT2' in audio_file:  # MP3 title
                    title = str(audio_file['TIT2'][0])
                elif 'TITLE' in audio_file:  # Other formats
                    title = str(audio_file['TITLE'][0])
                
                if 'TPE1' in audio_file:  # MP3 artist
                    artist = str(audio_file['TPE1'][0])
                elif 'ARTIST' in audio_file:  # Other formats
                    artist = str(audio_file['ARTIST'][0])
                    
                logger.info(f"Extracted metadata: {title} by {artist} ({duration}s)")
        except ImportError:
            logger.warning("Mutagen not available for metadata extraction")
        except Exception as e:
            logger.warning(f"Could not extract metadata: {e}")
        
        # Add to database
        conn = sqlite3.connect(DATABASE_PATH)
        cursor = conn.cursor()
        
        song_id = str(int(time.time() * 1000))  # Use milliseconds for uniqueness
        cursor.execute('''
            INSERT INTO songs (id, filename, title, artist, duration, path)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (song_id, filename, title, artist, duration, filepath))
        
        conn.commit()
        conn.close()
        
        logger.info(f"File uploaded successfully: {filename}")
        return jsonify({
            'message': 'File uploaded successfully', 
            'id': song_id,
            'title': title,
            'artist': artist,
            'duration': duration
        })
        
    except Exception as e:
        logger.error(f"File upload failed: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return jsonify({'error': f'Upload failed: {str(e)}'}), 500

@app.route('/api/settings', methods=['GET', 'POST'])
def handle_settings():
    """Get or update settings"""
    global settings
    
    try:
        if request.method == 'GET':
            return jsonify(settings)
        
        if request.method == 'POST':
            new_settings = request.json
            settings.update(new_settings)
            radio_manager.save_settings()
            
            # Broadcast settings update
            socketio.emit('settings_updated', settings)
            
            logger.info("Settings updated successfully")
            return jsonify({'message': 'Settings updated successfully'})
    except Exception as e:
        logger.error(f"Failed to handle settings: {e}")
        return jsonify({'error': 'Failed to handle settings'}), 500

@app.route('/api/announcements', methods=['GET', 'POST'])
def handle_announcements():
    """Get or update announcements"""
    try:
        if request.method == 'GET':
            return jsonify(radio_manager.load_announcements())
        
        if request.method == 'POST':
            announcements = request.json
            radio_manager.save_announcements(announcements)
            logger.info("Announcements updated successfully")
            return jsonify({'message': 'Announcements updated successfully'})
    except Exception as e:
        logger.error(f"Failed to handle announcements: {e}")
        return jsonify({'error': 'Failed to handle announcements'}), 500

# FM Transmitter API Routes
@app.route('/api/fm/start', methods=['POST'])
def start_fm_transmission():
    """Start FM transmission"""
    try:
        if not FM_AVAILABLE or not fm_transmitter:
            return jsonify({'error': 'FM transmitter not available'}), 400
        
        data = request.json or {}
        frequency = data.get('frequency', 87.6)
        station_name = data.get('station_name', settings.get('radioName', 'RadioLiro'))
        
        # Update frequency if provided
        fm_transmitter.frequency = frequency
        
        logger.info(f"Attempting to start FM transmission on {frequency} MHz")
        
        if fm_transmitter.start_transmission(station_name):
            logger.info(f"FM transmission started on {frequency} MHz")
            
            # Start audio streaming
            if audio_streamer:
                audio_streamer.start_streaming()
                logger.info("Audio streaming started")
                
                # If we have a current song playing, start streaming it
                if current_song and is_playing and current_song.get('path'):
                    if os.path.exists(current_song['path']):
                        audio_streamer.play_audio_file(current_song['path'])
                        logger.info(f"Started streaming current song: {current_song['title']}")
                    else:
                        logger.warning(f"Current song file not found: {current_song['path']}")
            
            # Broadcast FM status update
            socketio.emit('fm_status_update', {
                'transmitting': True,
                'frequency': frequency
            })
            
            return jsonify({'message': f'FM transmission started on {frequency} MHz'})
        else:
            # Get diagnostic information for troubleshooting
            try:
                diag = fm_transmitter.get_diagnostic_info()
                logger.error(f"Failed to start FM transmission. Diagnostic info: {diag}")
                
                error_msg = "Failed to start FM transmission"
                if not diag.get('sudo_access', False):
                    error_msg += " - No sudo access"
                if not diag.get('executable_exists', False):
                    error_msg += " - Executable not found"
                if not diag.get('is_raspberry_pi', False):
                    error_msg += " - Not running on Raspberry Pi"
                
                return jsonify({'error': error_msg, 'diagnostic': diag}), 500
            except Exception as diag_error:
                logger.error(f"Could not get diagnostic info: {diag_error}")
                return jsonify({'error': 'Failed to start FM transmission'}), 500
                
    except Exception as e:
        logger.error(f"FM transmission error: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return jsonify({'error': str(e)}), 500

@app.route('/api/fm/stop', methods=['POST'])
def stop_fm_transmission():
    """Stop FM transmission"""
    try:
        if not FM_AVAILABLE or not fm_transmitter:
            return jsonify({'error': 'FM transmitter not available'}), 400
        
        # Stop audio streaming
        if audio_streamer:
            audio_streamer.stop_streaming()
            logger.info("Audio streaming stopped")
        
        fm_transmitter.stop_transmission()
        logger.info("FM transmission stopped")
        
        # Broadcast FM status update
        socketio.emit('fm_status_update', {
            'transmitting': False,
            'frequency': fm_transmitter.frequency
        })
        
        return jsonify({'message': 'FM transmission stopped'})
    except Exception as e:
        logger.error(f"FM stop error: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/fm/status', methods=['GET'])
def get_fm_status():
    """Get FM transmission status"""
    try:
        if not FM_AVAILABLE or not fm_transmitter:
            return jsonify({'available': False, 'transmitting': False})
        
        status = fm_transmitter.get_status()
        
        # Add audio streaming status
        if audio_streamer:
            streaming_status = audio_streamer.get_status()
            status['audio_streaming'] = streaming_status
        
        return jsonify(status)
    except Exception as e:
        logger.error(f"Error getting FM status: {e}")
        return jsonify({'available': False, 'transmitting': False, 'error': str(e)})

@app.route('/api/fm/diagnostic', methods=['GET'])
def get_fm_diagnostic():
    """Get FM transmitter diagnostic information"""
    try:
        if not fm_transmitter:
            return jsonify({'error': 'FM transmitter not initialized'})
        
        diag = fm_transmitter.get_diagnostic_info()
        
        # Add audio streaming diagnostic info
        if audio_streamer:
            diag['audio_streaming'] = audio_streamer.get_status()
        
        return jsonify(diag)
    except Exception as e:
        logger.error(f"Error getting FM diagnostic: {e}")
        return jsonify({'error': str(e)})

# WebSocket Events with error handling
@socketio.on('connect')
def handle_connect():
    """Handle client connection"""
    logger.info('Client connected')
    try:
        emit('status_update', {
            'currentSong': current_song,
            'isPlaying': is_playing,
            'queue': queue,
            'currentTime': current_time
        })
        
        # Send FM status
        if FM_AVAILABLE and fm_transmitter:
            try:
                emit('fm_status_update', {
                    'transmitting': fm_transmitter.is_transmitting(),
                    'frequency': fm_transmitter.frequency
                })
            except Exception as e:
                logger.error(f"Error sending FM status: {e}")
    except Exception as e:
        logger.error(f"Error in handle_connect: {e}")

@socketio.on('disconnect')
def handle_disconnect():
    """Handle client disconnection"""
    logger.info('Client disconnected')

@socketio.on('play_song')
def handle_play_song(song_data):
    """Handle play song request"""
    global current_song, is_playing
    
    try:
        current_song = song_data
        is_playing = True
        
        logger.info(f"Playing song: {song_data['title']} by {song_data['artist']}")
        
        # If FM transmission is active, stream the audio
        if (FM_AVAILABLE and fm_transmitter and fm_transmitter.is_transmitting() and 
            audio_streamer and song_data.get('path') and os.path.exists(song_data['path'])):
            
            # Start streaming if not already started
            if not audio_streamer.is_streaming:
                audio_streamer.start_streaming()
            
            # Queue the song for FM transmission
            audio_streamer.play_audio_file(song_data['path'])
            logger.info(f"Streaming song to FM: {song_data['title']}")
        
        # Broadcast to all clients
        socketio.emit('song_changed', current_song)
        socketio.emit('playback_state', is_playing)
    except Exception as e:
        logger.error(f"Error in handle_play_song: {e}")

@socketio.on('toggle_playback')
def handle_toggle_playback():
    """Handle play/pause toggle"""
    global is_playing
    
    try:
        is_playing = not is_playing
        logger.info(f"Playback {'started' if is_playing else 'paused'}")
        
        # Handle FM streaming
        if FM_AVAILABLE and fm_transmitter and fm_transmitter.is_transmitting() and audio_streamer:
            if is_playing and current_song and current_song.get('path'):
                # Resume streaming
                if not audio_streamer.is_streaming:
                    audio_streamer.start_streaming()
                audio_streamer.play_audio_file(current_song['path'])
            else:
                # Pause streaming (will send silence)
                pass  # Audio streamer will automatically send silence when no audio is queued
        
        socketio.emit('playback_state', is_playing)
    except Exception as e:
        logger.error(f"Error in handle_toggle_playback: {e}")

@socketio.on('skip_next')
def handle_skip_next():
    """Handle skip to next song"""
    global current_song, queue
    
    try:
        if queue:
            current_song = queue.pop(0)
            logger.info(f"Skipping to next song: {current_song['title']}")
            
            # If FM transmission is active, stream the new song
            if (FM_AVAILABLE and fm_transmitter and fm_transmitter.is_transmitting() and 
                audio_streamer and current_song.get('path') and os.path.exists(current_song['path'])):
                
                audio_streamer.play_audio_file(current_song['path'])
                logger.info(f"Streaming next song to FM: {current_song['title']}")
            
            socketio.emit('song_changed', current_song)
            socketio.emit('queue_updated', queue)
    except Exception as e:
        logger.error(f"Error in handle_skip_next: {e}")

@socketio.on('skip_previous')
def handle_skip_previous():
    """Handle skip to previous song"""
    logger.info("Skip to previous song requested")

@socketio.on('add_to_queue')
def handle_add_to_queue(song_data):
    """Handle add song to queue"""
    global queue
    
    try:
        queue.append(song_data)
        logger.info(f"Added to queue: {song_data['title']}")
        
        socketio.emit('queue_updated', queue)
    except Exception as e:
        logger.error(f"Error in handle_add_to_queue: {e}")

@socketio.on('remove_from_queue')
def handle_remove_from_queue(song_id):
    """Handle remove song from queue"""
    global queue
    
    try:
        queue = [song for song in queue if song['id'] != song_id]
        logger.info(f"Removed song {song_id} from queue")
        
        socketio.emit('queue_updated', queue)
    except Exception as e:
        logger.error(f"Error in handle_remove_from_queue: {e}")

@socketio.on('set_volume')
def handle_set_volume(volume):
    """Handle volume change"""
    global settings
    
    try:
        settings['volume'] = volume
        radio_manager.save_settings()
        logger.info(f"Volume set to: {volume}")
    except Exception as e:
        logger.error(f"Error in handle_set_volume: {e}")

@socketio.on('update_settings')
def handle_update_settings(new_settings):
    """Handle settings update"""
    global settings
    
    try:
        settings.update(new_settings)
        radio_manager.save_settings()
        logger.info("Settings updated via WebSocket")
        
        socketio.emit('settings_updated', settings)
    except Exception as e:
        logger.error(f"Error in handle_update_settings: {e}")

def tts_announcement_thread():
    """Background thread for TTS announcements"""
    global settings
    
    while True:
        try:
            if settings.get('ttsEnabled', False):
                announcements = radio_manager.load_announcements()
                enabled_announcements = [ann for ann in announcements if ann.get('enabled', False)]
                
                if enabled_announcements:
                    import random
                    announcement = random.choice(enabled_announcements)
                    logger.info(f"TTS Announcement: {announcement['text']}")
                    
                    # Broadcast TTS event
                    socketio.emit('tts_announcement', {
                        'text': announcement['text'],
                        'timestamp': datetime.now().isoformat()
                    })
        except Exception as e:
            logger.error(f"TTS announcement error: {e}")
        
        # Wait 5 minutes between announcements
        time.sleep(300)

def time_update_thread():
    """Background thread for time updates"""
    global current_time, is_playing, current_song, queue, settings
    
    while True:
        try:
            if is_playing and current_song:
                current_time += 1
                
                # Broadcast time update every 5 seconds to reduce traffic
                if current_time % 5 == 0:
                    socketio.emit('time_update', current_time)
                
                # Auto-play next song if current song ends
                if current_time >= current_song.get('duration', 0):
                    if settings.get('autoPlayNext', True) and queue:
                        handle_skip_next()
                    else:
                        is_playing = False
                        socketio.emit('playback_state', is_playing)
                    
                    current_time = 0
        except Exception as e:
            logger.error(f"Time update error: {e}")
        
        time.sleep(1)

if __name__ == '__main__':
    try:
        logger.info("Starting Self Radio Host backend...")
        
        # Start background threads
        logger.info("Starting background threads...")
        tts_thread = threading.Thread(target=tts_announcement_thread, daemon=True)
        tts_thread.start()
        
        time_thread = threading.Thread(target=time_update_thread, daemon=True)
        time_thread.start()
        
        # Log startup information
        logger.info(f"Project root: {PROJECT_ROOT}")
        logger.info(f"Music directory: {MUSIC_DIR}")
        logger.info(f"FM Transmitter available: {FM_AVAILABLE}")
        logger.info(f"Audio streamer available: {audio_streamer is not None}")
        
        # Start the Flask-SocketIO server
        logger.info("Starting Flask-SocketIO server on port 5000")
        socketio.run(app, host='0.0.0.0', port=5000, debug=False, allow_unsafe_werkzeug=True)
        
    except Exception as e:
        logger.error(f"Failed to start server: {e}")
        import traceback
        logger.error(traceback.format_exc())
        sys.exit(1)