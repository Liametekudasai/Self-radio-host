import pygame
import threading
import time
from pathlib import Path
from typing import Optional, List, Dict, Callable

class AudioManager:
    """
    Audio playback manager for the radio station
    
    Handles music playback, queue management, and audio streaming
    """
    
    def __init__(self):
        # Initialize pygame mixer for audio playback
        pygame.mixer.pre_init(frequency=44100, size=-16, channels=2, buffer=512)
        pygame.mixer.init()
        
        # Audio state
        self.current_song: Optional[Dict] = None
        self.is_playing: bool = False
        self.is_paused: bool = False
        self.queue: List[Dict] = []
        self.volume: float = 0.7
        self.current_position: float = 0.0
        self.song_length: float = 0.0
        
        # Threading
        self.playback_thread: Optional[threading.Thread] = None
        self.position_thread: Optional[threading.Thread] = None
        self.running = True
        
        # Callbacks for events
        self.on_song_changed: Optional[Callable] = None
        self.on_playback_state_changed: Optional[Callable] = None
        self.on_position_changed: Optional[Callable] = None
        self.on_queue_changed: Optional[Callable] = None
        
        # Start position tracking thread
        self.start_position_tracking()
    
    def set_callbacks(self, callbacks: Dict[str, Callable]):
        """Set callback functions for events"""
        self.on_song_changed = callbacks.get('on_song_changed')
        self.on_playback_state_changed = callbacks.get('on_playback_state_changed')
        self.on_position_changed = callbacks.get('on_position_changed')
        self.on_queue_changed = callbacks.get('on_queue_changed')
    
    def load_song(self, song: Dict) -> bool:
        """
        Load a song for playback
        
        Args:
            song (Dict): Song information with 'path' key
            
        Returns:
            bool: True if loaded successfully
        """
        try:
            song_path = song.get('path')
            if not song_path or not Path(song_path).exists():
                print(f"Song file not found: {song_path}")
                return False
            
            pygame.mixer.music.load(song_path)
            self.current_song = song
            self.current_position = 0.0
            self.song_length = song.get('duration', 0)
            
            if self.on_song_changed:
                self.on_song_changed(song)
            
            print(f"Loaded song: {song.get('title', 'Unknown')} by {song.get('artist', 'Unknown')}")
            return True
            
        except Exception as e:
            print(f"Error loading song: {e}")
            return False
    
    def play(self, song: Optional[Dict] = None) -> bool:
        """
        Start playback
        
        Args:
            song (Dict, optional): Song to play. If None, plays current song.
            
        Returns:
            bool: True if playback started successfully
        """
        try:
            if song:
                if not self.load_song(song):
                    return False
            
            if not self.current_song:
                print("No song loaded")
                return False
            
            pygame.mixer.music.play()
            self.is_playing = True
            self.is_paused = False
            
            if self.on_playback_state_changed:
                self.on_playback_state_changed(True)
            
            print(f"Started playing: {self.current_song.get('title', 'Unknown')}")
            return True
            
        except Exception as e:
            print(f"Error starting playback: {e}")
            return False
    
    def pause(self):
        """Pause playback"""
        if self.is_playing and not self.is_paused:
            pygame.mixer.music.pause()
            self.is_paused = True
            
            if self.on_playback_state_changed:
                self.on_playback_state_changed(False)
            
            print("Playback paused")
    
    def resume(self):
        """Resume playback"""
        if self.is_playing and self.is_paused:
            pygame.mixer.music.unpause()
            self.is_paused = False
            
            if self.on_playback_state_changed:
                self.on_playback_state_changed(True)
            
            print("Playback resumed")
    
    def stop(self):
        """Stop playback"""
        pygame.mixer.music.stop()
        self.is_playing = False
        self.is_paused = False
        self.current_position = 0.0
        
        if self.on_playback_state_changed:
            self.on_playback_state_changed(False)
        
        print("Playback stopped")
    
    def toggle_playback(self):
        """Toggle between play and pause"""
        if not self.is_playing:
            self.play()
        elif self.is_paused:
            self.resume()
        else:
            self.pause()
    
    def set_volume(self, volume: float):
        """
        Set playback volume
        
        Args:
            volume (float): Volume level (0.0 to 1.0)
        """
        self.volume = max(0.0, min(1.0, volume))
        pygame.mixer.music.set_volume(self.volume)
        print(f"Volume set to: {self.volume * 100:.0f}%")
    
    def add_to_queue(self, song: Dict):
        """Add song to playback queue"""
        self.queue.append(song)
        
        if self.on_queue_changed:
            self.on_queue_changed(self.queue)
        
        print(f"Added to queue: {song.get('title', 'Unknown')}")
    
    def remove_from_queue(self, song_id: str):
        """Remove song from queue by ID"""
        self.queue = [song for song in self.queue if song.get('id') != song_id]
        
        if self.on_queue_changed:
            self.on_queue_changed(self.queue)
        
        print(f"Removed song {song_id} from queue")
    
    def skip_to_next(self):
        """Skip to next song in queue"""
        if self.queue:
            next_song = self.queue.pop(0)
            self.play(next_song)
            
            if self.on_queue_changed:
                self.on_queue_changed(self.queue)
            
            return True
        else:
            print("Queue is empty")
            return False
    
    def get_queue(self) -> List[Dict]:
        """Get current queue"""
        return self.queue.copy()
    
    def clear_queue(self):
        """Clear the playback queue"""
        self.queue.clear()
        
        if self.on_queue_changed:
            self.on_queue_changed(self.queue)
        
        print("Queue cleared")
    
    def start_position_tracking(self):
        """Start background thread for position tracking"""
        def position_tracker():
            while self.running:
                if self.is_playing and not self.is_paused:
                    # Note: pygame.mixer doesn't provide position info
                    # In production, use a more advanced audio library like python-vlc
                    self.current_position += 0.1
                    
                    if self.on_position_changed:
                        self.on_position_changed(self.current_position)
                    
                    # Auto-advance to next song when current song ends
                    if (self.song_length > 0 and 
                        self.current_position >= self.song_length and 
                        self.queue):
                        self.skip_to_next()
                
                time.sleep(0.1)
        
        self.position_thread = threading.Thread(target=position_tracker, daemon=True)
        self.position_thread.start()
    
    def get_status(self) -> Dict:
        """Get current audio manager status"""
        return {
            'current_song': self.current_song,
            'is_playing': self.is_playing and not self.is_paused,
            'is_paused': self.is_paused,
            'volume': self.volume,
            'current_position': self.current_position,
            'song_length': self.song_length,
            'queue_length': len(self.queue)
        }
    
    def shutdown(self):
        """Shutdown the audio manager"""
        self.running = False
        self.stop()
        
        if self.position_thread:
            self.position_thread.join(timeout=1.0)
        
        pygame.mixer.quit()
        print("Audio manager shutdown")

# Example usage:
if __name__ == "__main__":
    def on_song_changed(song):
        print(f"Song changed: {song['title']}")
    
    def on_playback_state_changed(is_playing):
        print(f"Playback state: {'Playing' if is_playing else 'Stopped'}")
    
    def on_position_changed(position):
        print(f"Position: {position:.1f}s")
    
    def on_queue_changed(queue):
        print(f"Queue updated: {len(queue)} songs")
    
    audio_manager = AudioManager()
    audio_manager.set_callbacks({
        'on_song_changed': on_song_changed,
        'on_playback_state_changed': on_playback_state_changed,
        'on_position_changed': on_position_changed,
        'on_queue_changed': on_queue_changed
    })
    
    # Example song data
    test_song = {
        'id': 'test1',
        'title': 'Test Song',
        'artist': 'Test Artist',
        'duration': 180,
        'path': '/path/to/test/song.mp3'
    }
    
    # Test basic functionality
    print("Audio manager ready for testing")
    print("Use audio_manager.play(test_song) to test playback")