import threading
import time
import os
import subprocess
import logging
import queue
import wave
import struct
from pathlib import Path

logger = logging.getLogger(__name__)

class AudioStreamer:
    """
    Audio streaming manager that handles routing audio to FM transmitter
    """
    
    def __init__(self, fm_transmitter=None):
        self.fm_transmitter = fm_transmitter
        self.audio_queue = queue.Queue()
        self.streaming_thread = None
        self.is_streaming = False
        self.current_audio_file = None
        self.audio_position = 0
        self.sample_rate = 44100
        self.channels = 2
        self.bytes_per_sample = 2
        self._lock = threading.Lock()
        
    def start_streaming(self):
        """Start the audio streaming thread"""
        with self._lock:
            if self.is_streaming:
                logger.info("Audio streaming already active")
                return True
                
            self.is_streaming = True
            self.streaming_thread = threading.Thread(target=self._streaming_loop, daemon=True)
            self.streaming_thread.start()
            logger.info("Audio streaming loop started")
            return True
    
    def stop_streaming(self):
        """Stop the audio streaming"""
        with self._lock:
            if not self.is_streaming:
                return
                
            self.is_streaming = False
            
        if self.streaming_thread and self.streaming_thread.is_alive():
            self.streaming_thread.join(timeout=2.0)
            
        # Clear the queue
        while not self.audio_queue.empty():
            try:
                self.audio_queue.get_nowait()
            except queue.Empty:
                break
                
        logger.info("Audio streaming stopped")
    
    def play_audio_file(self, file_path):
        """Queue an audio file for streaming"""
        try:
            if not os.path.exists(file_path):
                logger.error(f"Audio file not found: {file_path}")
                return False
                
            self.current_audio_file = file_path
            self.audio_position = 0
            
            # Add file to queue
            self.audio_queue.put({
                'type': 'file',
                'path': file_path,
                'position': 0
            })
            
            logger.info(f"Queued audio file for streaming: {file_path}")
            return True
            
        except Exception as e:
            logger.error(f"Error queuing audio file: {e}")
            return False
    
    def _streaming_loop(self):
        """Main streaming loop"""
        logger.info("Audio streaming started")
        
        try:
            while self.is_streaming:
                try:
                    # Get next audio item from queue (with timeout)
                    try:
                        audio_item = self.audio_queue.get(timeout=0.1)
                        logger.info(f"Processing audio item: {audio_item}")
                    except queue.Empty:
                        # No audio in queue, send silence
                        self._send_silence_chunk()
                        continue
                    
                    if audio_item['type'] == 'file':
                        self._stream_audio_file(audio_item['path'])
                    
                except Exception as e:
                    logger.error(f"Error in streaming loop: {e}")
                    time.sleep(0.1)
                    
        except Exception as e:
            logger.error(f"Fatal error in streaming loop: {e}")
        finally:
            logger.info("Audio streaming loop ended")
    
    def _stream_audio_file(self, file_path):
        """Stream an audio file to FM transmitter"""
        try:
            logger.info(f"Streaming audio file: {file_path}")
            
            # Convert audio file to raw PCM if needed
            raw_audio_path = self._convert_to_raw_pcm(file_path)
            if not raw_audio_path:
                logger.error(f"Failed to convert audio file: {file_path}")
                return
            
            # Stream the raw audio data
            chunk_size = 4410  # 0.1 seconds at 44.1kHz stereo
            bytes_per_chunk = chunk_size * self.channels * self.bytes_per_sample
            
            try:
                with open(raw_audio_path, 'rb') as audio_file:
                    chunk_count = 0
                    while self.is_streaming:
                        chunk = audio_file.read(bytes_per_chunk)
                        if not chunk:
                            logger.info(f"End of audio file reached after {chunk_count} chunks")
                            break  # End of file
                        
                        # Pad chunk if it's smaller than expected
                        if len(chunk) < bytes_per_chunk:
                            padding = bytes_per_chunk - len(chunk)
                            chunk += b'\x00' * padding
                        
                        # Send chunk to FM transmitter
                        if self.fm_transmitter and self.fm_transmitter.is_transmitting():
                            self.fm_transmitter.send_audio(chunk)
                            chunk_count += 1
                            
                            # Log progress every 50 chunks (5 seconds)
                            if chunk_count % 50 == 0:
                                logger.debug(f"Streamed {chunk_count} audio chunks ({chunk_count * 0.1:.1f}s)")
                        else:
                            logger.warning("FM transmitter not available for audio streaming")
                            break
                        
                        # Update position
                        self.audio_position += len(chunk) // (self.channels * self.bytes_per_sample)
                        
                        # Small delay to maintain real-time playback
                        time.sleep(0.1)
                        
                    logger.info(f"Finished streaming audio file: {file_path}")
                        
            except Exception as e:
                logger.error(f"Error streaming audio data: {e}")
            finally:
                # Clean up temporary file
                if raw_audio_path != file_path and os.path.exists(raw_audio_path):
                    try:
                        os.remove(raw_audio_path)
                        logger.debug(f"Cleaned up temporary file: {raw_audio_path}")
                    except:
                        pass
                        
        except Exception as e:
            logger.error(f"Error in _stream_audio_file: {e}")
    
    def _convert_to_raw_pcm(self, file_path):
        """Convert audio file to raw PCM format suitable for FM transmission"""
        try:
            # Output raw PCM file (no WAV header)
            output_path = f"/tmp/fm_audio_{int(time.time())}.raw"
            
            cmd = [
                'ffmpeg', '-y',  # -y to overwrite output file
                '-i', file_path,
                '-ar', str(self.sample_rate),  # Sample rate: 44100 Hz
                '-ac', str(self.channels),     # Channels: 2 (stereo)
                '-f', 's16le',                 # Output format: signed 16-bit little-endian PCM (RAW, no header)
                '-loglevel', 'error',         # Reduce ffmpeg output
                output_path
            ]
            
            logger.debug(f"Converting audio: {' '.join(cmd)}")
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
            
            if result.returncode == 0 and os.path.exists(output_path):
                file_size = os.path.getsize(output_path)
                logger.info(f"Audio converted to raw PCM: {output_path} ({file_size} bytes)")
                return output_path
            else:
                logger.error(f"ffmpeg conversion failed (code {result.returncode}): {result.stderr}")
                return None
                
        except subprocess.TimeoutExpired:
            logger.error("Audio conversion timed out")
            return None
        except FileNotFoundError:
            logger.error("ffmpeg not found - please install ffmpeg")
            return None
        except Exception as e:
            logger.error(f"Error converting audio: {e}")
            return None
    
    def _send_silence_chunk(self):
        """Send a chunk of silence to FM transmitter"""
        try:
            if self.fm_transmitter and self.fm_transmitter.is_transmitting():
                # Generate 0.1 seconds of silence
                chunk_size = int(self.sample_rate * 0.1) * self.channels * self.bytes_per_sample
                silence_chunk = b'\x00' * chunk_size
                self.fm_transmitter.send_audio(silence_chunk)
            
            time.sleep(0.1)
            
        except Exception as e:
            logger.error(f"Error sending silence: {e}")
    
    def get_status(self):
        """Get streaming status"""
        return {
            'is_streaming': self.is_streaming,
            'current_file': self.current_audio_file,
            'position': self.audio_position,
            'queue_size': self.audio_queue.qsize(),
            'streaming_thread_alive': self.streaming_thread.is_alive() if self.streaming_thread else False
        }

# Global audio streamer instance
audio_streamer = None

def get_audio_streamer(fm_transmitter=None):
    """Get or create the global audio streamer instance"""
    global audio_streamer
    
    if audio_streamer is None:
        audio_streamer = AudioStreamer(fm_transmitter)
        logger.info("Created new audio streamer instance")
    elif fm_transmitter and audio_streamer.fm_transmitter != fm_transmitter:
        audio_streamer.fm_transmitter = fm_transmitter
        logger.info("Updated audio streamer FM transmitter reference")
    
    return audio_streamer