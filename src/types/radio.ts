export interface Song {
  id: string;
  filename: string;
  title: string;
  artist: string;
  duration: number;
  path: string;
}

export interface Playlist {
  id: string;
  name: string;
  songs: Song[];
  createdAt: string;
  updatedAt: string;
}

export interface RadioState {
  isPlaying: boolean;
  currentSong: Song | null;
  queue: Song[];
  volume: number;
  currentTime: number;
  radioName: string;
}

export interface Settings {
  radioName: string;
  streamingPort: number;
  volume: number;
  autoPlayNext: boolean;
  ttsEnabled: boolean;
  ttsVolume: number;
}

export interface Announcement {
  id: string;
  text: string;
  schedule?: string;
  enabled: boolean;
}