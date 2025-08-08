import subprocess
import os
import logging
import threading
import time
import signal
import tempfile
from pathlib import Path

logger = logging.getLogger(__name__)

class FMTransmitter:
    """
    FM transmission using PiFmRds for Raspberry Pi
    
    WARNING: Check local regulations before transmitting!
    This is for educational/personal use only.
    """
    
    def __init__(self, frequency=87.6, power=0.1):
        self.frequency = frequency  # FM frequency (87.6 MHz)
        self.power = power  # Transmission power (keep low!)
        self.process = None
        self.audio_fifo = "/tmp/radio_audio_fifo"
        self.audio_thread = None
        self.running = False
        self._lock = threading.Lock()
        self._audio_buffer = []
        self._buffer_lock = threading.Lock()
        self._fifo_writer = None
        
        # Find the correct executable
        self.pifm_cmd = self._find_pifm_executable()
        
    def _find_pifm_executable(self):
        """Find the correct PiFmRds executable"""
        try:
            # First try the setuid wrapper (preferred method)
            wrapper_path = '/usr/local/bin/pifm_wrapper'
            if os.path.exists(wrapper_path) and os.access(wrapper_path, os.X_OK):
                logger.info(f"Found FM transmitter setuid wrapper: {wrapper_path}")
                return wrapper_path
            
            # Try direct executables in common locations
            possible_paths = [
                '/usr/local/bin/pifmrds',
                '/usr/local/bin/pi_fm_rds',
                '/usr/bin/pifmrds',
                '/usr/bin/pi_fm_rds'
            ]
            
            for path in possible_paths:
                if os.path.exists(path) and os.access(path, os.X_OK):
                    logger.info(f"Found FM transmitter executable: {path}")
                    return path
            
            # Try using which command
            for cmd in ['pifmrds', 'pi_fm_rds']:
                try:
                    result = subprocess.run(['which', cmd], capture_output=True, text=True, timeout=5)
                    if result.returncode == 0:
                        executable_path = result.stdout.strip()
                        if os.path.exists(executable_path) and os.access(executable_path, os.X_OK):
                            logger.info(f"Found FM transmitter via which: {executable_path}")
                            return executable_path
                except Exception as e:
                    logger.debug(f"Error checking for {cmd}: {e}")
                    continue
            
            logger.warning("No PiFmRds executable found")
            return None
            
        except Exception as e:
            logger.error(f"Error finding PiFmRds executable: {e}")
            return None
        
    def is_available(self):
        """Check if PiFmRds is available"""
        return self.pifm_cmd is not None
    
    def setup_audio_pipe(self):
        """Create named pipe for audio streaming"""
        try:
            # Remove existing FIFO if it exists
            if os.path.exists(self.audio_fifo):
                try:
                    os.remove(self.audio_fifo)
                    logger.debug(f"Removed existing FIFO: {self.audio_fifo}")
                except OSError as e:
                    logger.warning(f"Could not remove existing FIFO: {e}")
            
            # Create new FIFO with proper permissions
            os.mkfifo(self.audio_fifo, 0o666)
            logger.info(f"Audio FIFO created: {self.audio_fifo}")
            
            # Verify FIFO was created successfully
            if not os.path.exists(self.audio_fifo):
                raise Exception("FIFO was not created successfully")
                
            return True
            
        except Exception as e:
            logger.error(f"Failed to create audio FIFO: {e}")
            return False
    
    def _audio_writer_thread(self):
        """Thread that continuously writes audio data to the FIFO"""
        logger.info("Audio writer thread started")
        
        try:
            # Open FIFO for writing (this will block until PiFmRds opens it for reading)
            logger.debug("Opening FIFO for writing...")
            self._fifo_writer = open(self.audio_fifo, 'wb', buffering=0)
            logger.info("FIFO opened successfully for writing")
            
            # Generate silence parameters (16-bit stereo at 44.1kHz)
            sample_rate = 44100
            channels = 2
            bytes_per_sample = 2
            chunk_duration = 0.1  # 100ms chunks
            chunk_size = int(sample_rate * chunk_duration * channels * bytes_per_sample)
            silence_chunk = b'\x00' * chunk_size
            
            logger.debug(f"Audio parameters: {sample_rate}Hz, {channels}ch, {bytes_per_sample}B/sample, {chunk_size}B chunks")
            
            # Use the lock-free check inside the loop for performance
            while self.running and self.is_transmitting():
                try:
                    # Get audio data from buffer or use silence
                    audio_data = None
                    with self._buffer_lock:
                        if self._audio_buffer:
                            audio_data = self._audio_buffer.pop(0)
                    
                    if audio_data is None:
                        audio_data = silence_chunk
                    
                    # Write to FIFO
                    self._fifo_writer.write(audio_data)
                    self._fifo_writer.flush()
                    
                    # Maintain timing
                    time.sleep(chunk_duration)
                    
                except (BrokenPipeError, OSError) as e:
                    logger.warning(f"FIFO write error (PiFmRds may have stopped): {e}")
                    break
                except Exception as e:
                    logger.error(f"Error in audio writer thread: {e}")
                    time.sleep(0.1)
                    
        except Exception as e:
            logger.error(f"Fatal error in audio writer thread: {e}")
        finally:
            if self._fifo_writer:
                try:
                    self._fifo_writer.close()
                except:
                    pass
                self._fifo_writer = None

            # If the process died, make sure we clean it up
            with self._lock:
                self._reap_process()

            logger.info("Audio writer thread stopped")

    def _reap_process(self):
        """
        Checks if the process has terminated and cleans up resources if it has.
        MUST be called from within a lock.
        """
        if not self.process:
            return

        poll_result = self.process.poll()
        if poll_result is not None:
            logger.warning(f"Reaping terminated PiFmRds process (exit code: {poll_result})")

            # Try to get output for debugging
            try:
                stdout, stderr = self.process.communicate(timeout=0.1)
                stdout_str = stdout.decode('utf-8', 'ignore')
                stderr_str = stderr.decode('utf-8', 'ignore')
                if stdout_str.strip():
                    logger.info(f"PiFmRds stdout: {stdout_str.strip()}")
                if stderr_str.strip():
                    logger.warning(f"PiFmRds stderr: {stderr_str.strip()}")
            except Exception:
                pass # Ignore errors during reaping

            self.process = None
            self.running = False
            # Don't call _cleanup() here to avoid recursive locking issues
            # The main methods (start/stop) are responsible for full cleanup.
    
    def send_audio(self, audio_data):
        """Queue audio data for transmission"""
        try:
            if self.is_transmitting():
                with self._buffer_lock:
                    # Keep buffer size reasonable (max 2 seconds of audio)
                    max_buffer_size = 20  # 20 chunks of 0.1s each = 2 seconds
                    if len(self._audio_buffer) < max_buffer_size:
                        self._audio_buffer.append(audio_data)
                    else:
                        # Buffer full, replace oldest data
                        self._audio_buffer.pop(0)
                        self._audio_buffer.append(audio_data)
                        
        except Exception as e:
            logger.error(f"Error queuing audio data: {e}")
    
    def test_sudo_access(self):
        """Test if we can run FM transmitter commands"""
        try:
            # If using setuid wrapper, no sudo needed
            if self.pifm_cmd and 'pifm_wrapper' in self.pifm_cmd:
                # Test the wrapper directly
                try:
                    # Try to execute it with invalid args to test access
                    test_result = subprocess.run([self.pifm_cmd, '--test'], 
                                               capture_output=True, text=True, timeout=3)
                    # Any response (even error) means we can execute it
                    logger.info(f"Setuid wrapper test: return code {test_result.returncode}")
                    return True
                except subprocess.TimeoutExpired:
                    # Timeout is actually good - means the command started
                    logger.info("Setuid wrapper test: command started (timeout expected)")
                    return True
                except Exception as e:
                    logger.warning(f"Setuid wrapper test failed: {e}")
                    return False
            
            # For direct executables, test sudo access
            try:
                result = subprocess.run(['sudo', '-n', 'true'], capture_output=True, text=True, timeout=5)
                if result.returncode != 0:
                    logger.error(f"Basic sudo test failed: {result.stderr}")
                    return False
                
                logger.info("Sudo access test passed")
                return True
                
            except subprocess.TimeoutExpired:
                logger.error("Sudo test timed out")
                return False
                
        except Exception as e:
            logger.error(f"Error testing sudo access: {e}")
            return False
    
    def start_transmission(self, station_name="RadioLiro", rds_text="Your Personal Radio"):
        """Start FM transmission"""
        with self._lock:
            try:
                # Clean up any previously terminated process
                self._reap_process()

                if not self.is_available():
                    logger.error("PiFmRds not available")
                    return False
                    
                if self.is_transmitting():
                    logger.warning("FM transmission already running")
                    return True
                
                logger.info(f"Starting FM transmission on {self.frequency} MHz")
                logger.info(f"Station: {station_name}, RDS: {rds_text}")
                logger.info(f"Using executable: {self.pifm_cmd}")
                
                # Test access first
                if not self.test_sudo_access():
                    logger.error("Cannot execute FM transmitter - permission denied")
                    return False
                
                # Setup audio pipe
                if not self.setup_audio_pipe():
                    logger.error("Failed to setup audio pipe")
                    return False
                
                # Clear audio buffer
                with self._buffer_lock:
                    self._audio_buffer.clear()
                
                # Determine if we need sudo
                use_sudo = 'pifm_wrapper' not in self.pifm_cmd
                logger.info(f"Using sudo: {use_sudo}")
                
                # Build command with proper arguments
                if use_sudo:
                    cmd = [
                        "sudo", self.pifm_cmd,
                        "-freq", str(self.frequency),
                        "-audio", self.audio_fifo,
                        "-ps", station_name[:8],  # Station name (max 8 chars)
                        "-rt", rds_text[:64]      # Radio text (max 64 chars)
                    ]
                else:
                    cmd = [
                        self.pifm_cmd,
                        "-freq", str(self.frequency),
                        "-audio", self.audio_fifo,
                        "-ps", station_name[:8],  # Station name (max 8 chars)
                        "-rt", rds_text[:64]      # Radio text (max 64 chars)
                    ]
                
                logger.info(f"Executing command: {' '.join(cmd)}")
                
                # Start the PiFmRds process
                try:
                    self.process = subprocess.Popen(
                        cmd, 
                        stdout=subprocess.PIPE, 
                        stderr=subprocess.PIPE,
                        preexec_fn=os.setsid,  # Create new process group
                        cwd="/tmp",  # Run from /tmp to avoid permission issues
                        env=dict(os.environ, LC_ALL='C')  # Set locale
                    )
                    
                    logger.info(f"PiFmRds process started with PID: {self.process.pid}")
                    
                except Exception as e:
                    logger.error(f"Failed to start PiFmRds process: {e}")
                    self._cleanup()
                    return False
                
                # Start audio writer thread AFTER starting PiFmRds
                self.running = True
                self.audio_thread = threading.Thread(target=self._audio_writer_thread, daemon=True)
                self.audio_thread.start()
                logger.info("Audio writer thread started")
                
                # Give the process time to start up. A short sleep is needed
                # for poll() to work correctly on a process that fails instantly.
                time.sleep(1.5)
                
                # Check if process is still running.
                self._reap_process()
                if not self.is_transmitting():
                    logger.error("PiFmRds failed to start or terminated prematurely.")
                    self._cleanup()
                    return False
                
                logger.info("FM transmission started successfully")
                return True
                
            except Exception as e:
                logger.error(f"Exception in start_transmission: {e}")
                import traceback
                logger.error(traceback.format_exc())
                self._cleanup()
                return False
    
    def _cleanup(self):
        """Clean up resources"""
        try:
            # Stop audio thread
            self.running = False
            
            if self.audio_thread and self.audio_thread.is_alive():
                self.audio_thread.join(timeout=3.0)
            
            # Close FIFO writer
            if self._fifo_writer:
                try:
                    self._fifo_writer.close()
                except:
                    pass
                self._fifo_writer = None
            
            # Clear audio buffer
            with self._buffer_lock:
                self._audio_buffer.clear()
            
            # Clean up FIFO
            if os.path.exists(self.audio_fifo):
                try:
                    os.remove(self.audio_fifo)
                    logger.debug("Audio FIFO cleaned up")
                except OSError as e:
                    logger.warning(f"Could not remove FIFO: {e}")
                    
        except Exception as e:
            logger.error(f"Error in cleanup: {e}")
    
    def stop_transmission(self):
        """Stop FM transmission"""
        with self._lock:
            try:
                logger.info("Stopping FM transmission")
                
                # Stop audio thread first
                self.running = False
                
                if self.audio_thread and self.audio_thread.is_alive():
                    self.audio_thread.join(timeout=3.0)
                
                # Stop the PiFmRds process
                if self.process:
                    try:
                        # Try graceful termination first
                        logger.debug("Sending SIGTERM to PiFmRds process")
                        os.killpg(os.getpgid(self.process.pid), signal.SIGTERM)
                        
                        # Wait for graceful shutdown
                        try:
                            self.process.wait(timeout=5)
                            logger.info("PiFmRds process terminated gracefully")
                        except subprocess.TimeoutExpired:
                            # Force kill if graceful termination fails
                            logger.warning("Graceful termination failed, force killing")
                            os.killpg(os.getpgid(self.process.pid), signal.SIGKILL)
                            self.process.wait()
                            
                    except ProcessLookupError:
                        # Process already terminated
                        logger.debug("PiFmRds process already terminated")
                    except Exception as e:
                        logger.error(f"Error terminating PiFmRds process: {e}")
                    
                    self.process = None
                
                # Clean up resources
                self._cleanup()
                
                logger.info("FM transmission stopped successfully")
                
            except Exception as e:
                logger.error(f"Error stopping FM transmission: {e}")
    
    def is_transmitting(self):
        """
        Check if FM transmission is active. This is a lock-free, read-only check.
        It may briefly report true for a process that has just died.
        """
        if self.process is None:
            return False
        
        # poll() is thread-safe. Returns None if running, or exit code if terminated.
        return self.process.poll() is None
    
    def get_status(self):
        """Get detailed status information"""
        with self._lock:
            # Ensure we have the latest process status
            self._reap_process()

            try:
                is_transmitting = self.is_transmitting()
                return {
                    'available': self.is_available(),
                    'transmitting': is_transmitting,
                    'frequency': self.frequency,
                    'power': self.power,
                    'executable': self.pifm_cmd,
                    'process_id': self.process.pid if is_transmitting and self.process else None,
                    'sudo_access': self.test_sudo_access(),
                    'using_setuid_wrapper': 'pifm_wrapper' in (self.pifm_cmd or ''),
                    'fifo_exists': os.path.exists(self.audio_fifo),
                    'audio_buffer_size': len(self._audio_buffer) if hasattr(self, '_audio_buffer') else 0,
                    'audio_thread_alive': self.audio_thread.is_alive() if self.audio_thread else False
                }
            except Exception as e:
                logger.error(f"Error getting status: {e}")
                return {
                    'available': False,
                    'transmitting': False,
                    'frequency': self.frequency,
                    'error': str(e)
                }
    
    def get_diagnostic_info(self):
        """Get diagnostic information for troubleshooting"""
        try:
            info = {
                'executable_found': self.pifm_cmd,
                'executable_exists': os.path.exists(self.pifm_cmd) if self.pifm_cmd else False,
                'executable_executable': os.access(self.pifm_cmd, os.X_OK) if self.pifm_cmd else False,
                'sudo_access': False,  # Will be set below
                'fifo_path': self.audio_fifo,
                'fifo_exists': os.path.exists(self.audio_fifo),
                'frequency': self.frequency,
                'power': self.power,
                'using_setuid_wrapper': 'pifm_wrapper' in (self.pifm_cmd or ''),
                'is_raspberry_pi': False,  # Will be set below
                'hardware': 'Unknown',
                'process_running': self.is_transmitting(),
                'process_id': self.process.pid if self.process else None,
                'audio_buffer_size': len(self._audio_buffer) if hasattr(self, '_audio_buffer') else 0,
                'audio_thread_alive': self.audio_thread.is_alive() if self.audio_thread else False,
                'fifo_writer_open': self._fifo_writer is not None
            }
            
            # Test sudo access with timeout
            try:
                info['sudo_access'] = self.test_sudo_access()
            except Exception as e:
                logger.warning(f"Error testing sudo access: {e}")
                info['sudo_access'] = False
            
            # Check if we're on a Raspberry Pi
            try:
                with open('/proc/cpuinfo', 'r') as f:
                    cpuinfo = f.read()
                    info['is_raspberry_pi'] = 'Raspberry Pi' in cpuinfo
                    if info['is_raspberry_pi']:
                        info['hardware'] = 'Raspberry Pi'
                    elif 'ARM' in cpuinfo or 'aarch64' in cpuinfo:
                        info['hardware'] = 'ARM'
                    else:
                        info['hardware'] = 'Other'
            except Exception as e:
                logger.warning(f"Error reading /proc/cpuinfo: {e}")
                info['is_raspberry_pi'] = False
                info['hardware'] = 'Unknown'
            
            # Additional debugging info
            try:
                # Check current user
                info['current_user'] = os.getenv('USER', 'unknown')
                
                # Check if user is in sudo group
                try:
                    result = subprocess.run(['groups'], capture_output=True, text=True, timeout=5)
                    info['user_groups'] = result.stdout.strip() if result.returncode == 0 else 'unknown'
                    info['in_sudo_group'] = 'sudo' in info['user_groups']
                except Exception:
                    info['user_groups'] = 'unknown'
                    info['in_sudo_group'] = False
                
                # Check sudoers file
                sudoers_file = '/etc/sudoers.d/radio-fm-transmitter'
                info['sudoers_file_exists'] = os.path.exists(sudoers_file)
                
                # Check setuid wrapper
                wrapper_path = '/usr/local/bin/pifm_wrapper'
                info['setuid_wrapper_exists'] = os.path.exists(wrapper_path)
                if info['setuid_wrapper_exists']:
                    try:
                        stat_info = os.stat(wrapper_path)
                        info['setuid_wrapper_permissions'] = oct(stat_info.st_mode)[-4:]
                        info['setuid_wrapper_owner'] = stat_info.st_uid == 0  # root owned
                        info['setuid_wrapper_setuid'] = bool(stat_info.st_mode & 0o4000)  # setuid bit
                    except Exception:
                        info['setuid_wrapper_permissions'] = 'unknown'
                        info['setuid_wrapper_owner'] = False
                        info['setuid_wrapper_setuid'] = False
                
                # Check available executables
                info['available_executables'] = []
                for path in ['/usr/local/bin/pifmrds', '/usr/local/bin/pi_fm_rds', 
                           '/usr/bin/pifmrds', '/usr/bin/pi_fm_rds']:
                    if os.path.exists(path):
                        info['available_executables'].append({
                            'path': path,
                            'executable': os.access(path, os.X_OK),
                            'size': os.path.getsize(path) if os.path.exists(path) else 0
                        })
                
            except Exception as e:
                logger.error(f"Error getting additional diagnostic info: {e}")
            
            return info
            
        except Exception as e:
            logger.error(f"Error in get_diagnostic_info: {e}")
            return {
                'error': str(e),
                'available': False,
                'executable_found': None
            }

# Example usage
if __name__ == "__main__":
    fm = FMTransmitter(frequency=87.6)
    
    print("FM Transmitter Diagnostic Information:")
    print("=" * 40)
    diag = fm.get_diagnostic_info()
    for key, value in diag.items():
        print(f"{key}: {value}")
    
    if fm.is_available():
        print(f"\nFM transmitter available: {fm.pifm_cmd}")
        
        if fm.start_transmission("RadioLiro", "Now playing your favorite music!"):
            print("FM transmission started on 87.6 MHz")
            print("WARNING: Check local regulations before transmitting!")
            
            # Keep running until interrupted
            try:
                while fm.is_transmitting():
                    time.sleep(1)
                    print(f"Status: {fm.get_status()}")
            except KeyboardInterrupt:
                pass
            finally:
                fm.stop_transmission()
        else:
            print("Failed to start FM transmission")
            print("\nDiagnostic info:")
            for key, value in fm.get_diagnostic_info().items():
                print(f"  {key}: {value}")
    else:
        print("FM transmitter not available")
        print("Make sure PiFmRds is installed and you have proper permissions")