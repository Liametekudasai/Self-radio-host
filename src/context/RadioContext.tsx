import React, { createContext, useContext, useReducer, useEffect, ReactNode } from 'react';
import { io, Socket } from 'socket.io-client';
import { RadioState, Song, Settings } from '../types/radio';

interface RadioContextType {
  state: RadioState;
  settings: Settings;
  socket: Socket | null;
  connected: boolean;
  playSong: (song: Song) => void;
  pauseToggle: () => void;
  skipNext: () => void;
  skipPrevious: () => void;
  addToQueue: (song: Song) => void;
  removeFromQueue: (songId: string) => void;
  updateSettings: (newSettings: Partial<Settings>) => void;
  setVolume: (volume: number) => void;
  uploadFile: (file: File) => Promise<boolean>;
  getSongs: () => Promise<Song[]>;
}

const RadioContext = createContext<RadioContextType | undefined>(undefined);

type RadioAction =
  | { type: 'SET_PLAYING'; payload: boolean }
  | { type: 'SET_CURRENT_SONG'; payload: Song | null }
  | { type: 'SET_QUEUE'; payload: Song[] }
  | { type: 'SET_VOLUME'; payload: number }
  | { type: 'SET_CURRENT_TIME'; payload: number }
  | { type: 'SET_RADIO_NAME'; payload: string }
  | { type: 'ADD_TO_QUEUE'; payload: Song }
  | { type: 'REMOVE_FROM_QUEUE'; payload: string }
  | { type: 'SET_CONNECTED'; payload: boolean };

const initialState: RadioState = {
  isPlaying: false,
  currentSong: null,
  queue: [],
  volume: 0.7,
  currentTime: 0,
  radioName: 'RadioLiro'
};

const initialSettings: Settings = {
  radioName: 'RadioLiro',
  streamingPort: 8080,
  volume: 70,
  autoPlayNext: true,
  ttsEnabled: true,
  ttsVolume: 80
};

function radioReducer(state: RadioState, action: RadioAction): RadioState {
  switch (action.type) {
    case 'SET_PLAYING':
      return { ...state, isPlaying: action.payload };
    case 'SET_CURRENT_SONG':
      return { ...state, currentSong: action.payload };
    case 'SET_QUEUE':
      return { ...state, queue: action.payload };
    case 'SET_VOLUME':
      return { ...state, volume: action.payload };
    case 'SET_CURRENT_TIME':
      return { ...state, currentTime: action.payload };
    case 'SET_RADIO_NAME':
      return { ...state, radioName: action.payload };
    case 'ADD_TO_QUEUE':
      return { ...state, queue: [...state.queue, action.payload] };
    case 'REMOVE_FROM_QUEUE':
      return { ...state, queue: state.queue.filter(song => song.id !== action.payload) };
    default:
      return state;
  }
}

interface RadioProviderProps {
  children: ReactNode;
}

export function RadioProvider({ children }: RadioProviderProps) {
  const [state, dispatch] = useReducer(radioReducer, initialState);
  const [settings, setSettings] = React.useState<Settings>(initialSettings);
  const [socket, setSocket] = React.useState<Socket | null>(null);
  const [connected, setConnected] = React.useState(false);

  // Determine backend URL
  const getBackendUrl = () => {
    const protocol = window.location.protocol === 'https:' ? 'https:' : 'http:';
    const hostname = window.location.hostname;
    return `${protocol}//${hostname}:5000`;
  };

  const backendUrl = getBackendUrl();

  useEffect(() => {
    console.log('Connecting to backend at:', backendUrl);
    
    const newSocket = io(backendUrl, {
      transports: ['websocket', 'polling'],
      timeout: 20000,
      forceNew: true
    });
    
    setSocket(newSocket);

    newSocket.on('connect', () => {
      console.log('Connected to backend');
      setConnected(true);
      // Request initial status
      fetchStatus();
      fetchSettings();
    });

    newSocket.on('disconnect', () => {
      console.log('Disconnected from backend');
      setConnected(false);
    });

    newSocket.on('connect_error', (error) => {
      console.error('Connection error:', error);
      setConnected(false);
    });

    newSocket.on('song_changed', (song: Song) => {
      console.log('Song changed:', song);
      dispatch({ type: 'SET_CURRENT_SONG', payload: song });
    });

    newSocket.on('playback_state', (isPlaying: boolean) => {
      console.log('Playback state changed:', isPlaying);
      dispatch({ type: 'SET_PLAYING', payload: isPlaying });
    });

    newSocket.on('queue_updated', (queue: Song[]) => {
      console.log('Queue updated:', queue);
      dispatch({ type: 'SET_QUEUE', payload: queue });
    });

    newSocket.on('time_update', (currentTime: number) => {
      dispatch({ type: 'SET_CURRENT_TIME', payload: currentTime });
    });

    newSocket.on('settings_updated', (newSettings: Settings) => {
      console.log('Settings updated:', newSettings);
      setSettings(newSettings);
    });

    return () => {
      newSocket.close();
    };
  }, [backendUrl]);

  const fetchStatus = async () => {
    try {
      const response = await fetch(`${backendUrl}/api/status`);
      if (response.ok) {
        const status = await response.json();
        dispatch({ type: 'SET_CURRENT_SONG', payload: status.currentSong });
        dispatch({ type: 'SET_PLAYING', payload: status.isPlaying });
        dispatch({ type: 'SET_QUEUE', payload: status.queue || [] });
        dispatch({ type: 'SET_CURRENT_TIME', payload: status.currentTime || 0 });
        dispatch({ type: 'SET_VOLUME', payload: status.volume || 0.7 });
      }
    } catch (error) {
      console.error('Failed to fetch status:', error);
    }
  };

  const fetchSettings = async () => {
    try {
      const response = await fetch(`${backendUrl}/api/settings`);
      if (response.ok) {
        const fetchedSettings = await response.json();
        setSettings(fetchedSettings);
      }
    } catch (error) {
      console.error('Failed to fetch settings:', error);
    }
  };

  const playSong = (song: Song) => {
    console.log('Playing song:', song);
    socket?.emit('play_song', song);
  };

  const pauseToggle = () => {
    console.log('Toggling playback');
    socket?.emit('toggle_playback');
  };

  const skipNext = () => {
    console.log('Skipping to next');
    socket?.emit('skip_next');
  };

  const skipPrevious = () => {
    console.log('Skipping to previous');
    socket?.emit('skip_previous');
  };

  const addToQueue = (song: Song) => {
    console.log('Adding to queue:', song);
    dispatch({ type: 'ADD_TO_QUEUE', payload: song });
    socket?.emit('add_to_queue', song);
  };

  const removeFromQueue = (songId: string) => {
    console.log('Removing from queue:', songId);
    dispatch({ type: 'REMOVE_FROM_QUEUE', payload: songId });
    socket?.emit('remove_from_queue', songId);
  };

  const updateSettings = async (newSettings: Partial<Settings>) => {
    try {
      const updatedSettings = { ...settings, ...newSettings };
      
      const response = await fetch(`${backendUrl}/api/settings`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(updatedSettings),
      });

      if (response.ok) {
        setSettings(updatedSettings);
        socket?.emit('update_settings', updatedSettings);
      } else {
        console.error('Failed to update settings');
      }
    } catch (error) {
      console.error('Error updating settings:', error);
    }
  };

  const setVolume = (volume: number) => {
    dispatch({ type: 'SET_VOLUME', payload: volume });
    socket?.emit('set_volume', volume);
  };

  const uploadFile = async (file: File): Promise<boolean> => {
    try {
      const formData = new FormData();
      formData.append('file', file);

      const response = await fetch(`${backendUrl}/api/upload`, {
        method: 'POST',
        body: formData,
      });

      if (response.ok) {
        const result = await response.json();
        console.log('File uploaded successfully:', result);
        return true;
      } else {
        console.error('Upload failed:', response.statusText);
        return false;
      }
    } catch (error) {
      console.error('Upload error:', error);
      return false;
    }
  };

  const getSongs = async (): Promise<Song[]> => {
    try {
      const response = await fetch(`${backendUrl}/api/songs`);
      if (response.ok) {
        const songs = await response.json();
        return songs;
      } else {
        console.error('Failed to fetch songs');
        return [];
      }
    } catch (error) {
      console.error('Error fetching songs:', error);
      return [];
    }
  };

  const value: RadioContextType = {
    state,
    settings,
    socket,
    connected,
    playSong,
    pauseToggle,
    skipNext,
    skipPrevious,
    addToQueue,
    removeFromQueue,
    updateSettings,
    setVolume,
    uploadFile,
    getSongs
  };

  return (
    <RadioContext.Provider value={value}>
      {children}
    </RadioContext.Provider>
  );
}

export function useRadio() {
  const context = useContext(RadioContext);
  if (context === undefined) {
    throw new Error('useRadio must be used within a RadioProvider');
  }
  return context;
}