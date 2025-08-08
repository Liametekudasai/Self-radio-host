import subprocess
import json
import os
from pathlib import Path

class PiperTTSEngine:
    """
    Integration with Piper TTS engine for radio announcements
    
    Installation:
    1. Download Piper from: https://github.com/rhasspy/piper/releases
    2. Download voice model (e.g., en_US-lessac-medium.onnx)
    3. Place both in /home/project/tts/ directory
    """
    
    def __init__(self, piper_path="/home/project/tts/piper", voice_model="en_US-lessac-medium"):
        self.piper_path = piper_path
        self.voice_model = voice_model
        self.voice_model_path = f"/home/project/tts/{voice_model}.onnx"
        self.output_dir = "/home/project/tts/output"
        
        # Create output directory
        os.makedirs(self.output_dir, exist_ok=True)
        
    def is_available(self):
        """Check if Piper TTS is properly installed"""
        return (
            os.path.exists(self.piper_path) and 
            os.path.exists(self.voice_model_path)
        )
    
    def text_to_speech(self, text, output_filename=None):
        """
        Convert text to speech using Piper TTS
        
        Args:
            text (str): Text to convert to speech
            output_filename (str): Output filename (optional)
            
        Returns:
            str: Path to generated audio file
        """
        if not self.is_available():
            raise Exception("Piper TTS not available. Please install Piper and voice models.")
        
        if not output_filename:
            import time
            output_filename = f"announcement_{int(time.time())}.wav"
        
        output_path = os.path.join(self.output_dir, output_filename)
        
        try:
            # Run Piper TTS command
            command = [
                self.piper_path,
                "--model", self.voice_model_path,
                "--output_file", output_path
            ]
            
            # Pass text via stdin
            process = subprocess.Popen(
                command,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            
            stdout, stderr = process.communicate(input=text)
            
            if process.returncode != 0:
                raise Exception(f"Piper TTS failed: {stderr}")
            
            return output_path
            
        except Exception as e:
            print(f"TTS Error: {e}")
            return None
    
    def generate_announcement(self, announcement_text, radio_name="RadioLiro"):
        """
        Generate a formatted radio announcement
        
        Args:
            announcement_text (str): The announcement text
            radio_name (str): Name of the radio station
            
        Returns:
            str: Path to generated audio file
        """
        # Format the announcement with radio station branding
        formatted_text = f"This is {radio_name}. {announcement_text}"
        
        return self.text_to_speech(formatted_text)
    
    def cleanup_old_files(self, max_age_hours=24):
        """
        Clean up old TTS files to save disk space
        
        Args:
            max_age_hours (int): Maximum age of files to keep in hours
        """
        import time
        
        current_time = time.time()
        max_age_seconds = max_age_hours * 3600
        
        for filename in os.listdir(self.output_dir):
            filepath = os.path.join(self.output_dir, filename)
            if os.path.isfile(filepath):
                file_age = current_time - os.path.getmtime(filepath)
                if file_age > max_age_seconds:
                    try:
                        os.remove(filepath)
                        print(f"Cleaned up old TTS file: {filename}")
                    except Exception as e:
                        print(f"Error cleaning up {filename}: {e}")

# Example usage:
if __name__ == "__main__":
    tts = PiperTTSEngine()
    
    if tts.is_available():
        print("Piper TTS is available")
        
        # Generate test announcement
        audio_file = tts.generate_announcement(
            "Welcome to our radio station! Now playing your favorite music.",
            "RadioLiro"
        )
        
        if audio_file:
            print(f"Generated TTS audio: {audio_file}")
        else:
            print("Failed to generate TTS audio")
    else:
        print("Piper TTS not available. Please install:")
        print("1. Download Piper from: https://github.com/rhasspy/piper/releases")
        print("2. Download voice model from: https://github.com/rhasspy/piper/blob/master/VOICES.md")
        print("3. Place both in /home/project/tts/ directory")