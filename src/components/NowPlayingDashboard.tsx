import React from 'react';
import { Play, Pause, SkipForward, SkipBack, Volume2, List, Shuffle, Repeat, AlertCircle } from 'lucide-react';
import { useRadio } from '../context/RadioContext';

export function NowPlayingDashboard() {
  const { state, playSong, pauseToggle, skipNext, skipPrevious, setVolume, removeFromQueue, connected } = useRadio();

  const formatTime = (seconds: number) => {
    const mins = Math.floor(seconds / 60);
    const secs = Math.floor(seconds % 60);
    return `${mins}:${secs.toString().padStart(2, '0')}`;
  };

  const formatDuration = (duration: number) => {
    return formatTime(duration);
  };

  return (
    <div className="space-y-6">
      {/* Connection Warning */}
      {!connected && (
        <div className="bg-red-50 border border-red-200 rounded-xl p-4 flex items-center space-x-3">
          <AlertCircle className="h-5 w-5 text-red-500" />
          <div>
            <p className="text-red-800 font-medium">Backend Connection Lost</p>
            <p className="text-red-600 text-sm">Playback controls are unavailable. Check if the backend service is running.</p>
          </div>
        </div>
      )}

      {/* Main Player Card */}
      <div className={`bg-gradient-to-br from-purple-900 via-blue-900 to-indigo-900 rounded-2xl p-8 text-white shadow-2xl ${
        !connected ? 'opacity-75' : ''
      }`}>
        <div className="flex flex-col lg:flex-row items-center space-y-6 lg:space-y-0 lg:space-x-8">
          {/* Album Art */}
          <div className="flex-shrink-0">
            <div className="w-48 h-48 bg-gradient-to-br from-purple-500 to-pink-500 rounded-2xl flex items-center justify-center shadow-2xl">
              {state.currentSong ? (
                <div className="text-center">
                  <div className="text-6xl mb-2">🎵</div>
                  <div className="text-sm font-medium opacity-90">Now Playing</div>
                  {!connected && (
                    <div className="text-xs text-red-300 mt-1">Offline</div>
                  )}
                </div>
              ) : (
                <div className="text-center opacity-60">
                  <div className="text-6xl mb-2">📻</div>
                  <div className="text-sm">No song selected</div>
                  {!connected && (
                    <div className="text-xs text-red-300 mt-1">Disconnected</div>
                  )}
                </div>
              )}
            </div>
          </div>

          {/* Song Info & Controls */}
          <div className="flex-1 text-center lg:text-left">
            <div className="mb-6">
              <h2 className="text-3xl font-bold mb-2">
                {state.currentSong?.title || 'No song playing'}
              </h2>
              <p className="text-xl text-blue-200">
                {state.currentSong?.artist || 'Select a song to begin'}
              </p>
              <p className="text-sm text-blue-300 mt-2">
                {state.currentSong?.filename || ''}
              </p>
            </div>

            {/* Progress Bar */}
            {state.currentSong && (
              <div className="mb-6">
                <div className="flex justify-between text-sm text-blue-200 mb-2">
                  <span>{formatTime(state.currentTime)}</span>
                  <span>{formatDuration(state.currentSong.duration)}</span>
                </div>
                <div className="w-full bg-white/20 rounded-full h-2">
                  <div 
                    className="bg-gradient-to-r from-yellow-400 to-orange-400 h-2 rounded-full transition-all duration-300"
                    style={{ 
                      width: `${state.currentSong.duration > 0 ? (state.currentTime / state.currentSong.duration) * 100 : 0}%` 
                    }}
                  ></div>
                </div>
              </div>
            )}

            {/* Main Controls */}
            <div className="flex items-center justify-center space-x-4 mb-6">
              <button
                onClick={skipPrevious}
                disabled={!connected}
                className="p-3 bg-white/20 hover:bg-white/30 rounded-full transition-all duration-200 hover:scale-110 disabled:opacity-50 disabled:cursor-not-allowed disabled:hover:scale-100"
              >
                <SkipBack className="h-6 w-6" />
              </button>
              
              <button
                onClick={pauseToggle}
                disabled={!state.currentSong || !connected}
                className="p-4 bg-gradient-to-r from-yellow-400 to-orange-400 hover:from-yellow-500 hover:to-orange-500 rounded-full transition-all duration-200 hover:scale-110 disabled:opacity-50 disabled:cursor-not-allowed disabled:hover:scale-100 shadow-lg"
              >
                {state.isPlaying ? (
                  <Pause className="h-8 w-8 text-white" />
                ) : (
                  <Play className="h-8 w-8 text-white" />
                )}
              </button>

              <button
                onClick={skipNext}
                disabled={!connected}
                className="p-3 bg-white/20 hover:bg-white/30 rounded-full transition-all duration-200 hover:scale-110 disabled:opacity-50 disabled:cursor-not-allowed disabled:hover:scale-100"
              >
                <SkipForward className="h-6 w-6" />
              </button>
            </div>

            {/* Secondary Controls */}
            <div className="flex items-center justify-center space-x-6">
              <button 
                className="flex items-center space-x-2 text-blue-200 hover:text-white transition-colors disabled:opacity-50"
                disabled={!connected}
              >
                <Shuffle className="h-5 w-5" />
                <span className="text-sm">Shuffle</span>
              </button>
              <button 
                className="flex items-center space-x-2 text-blue-200 hover:text-white transition-colors disabled:opacity-50"
                disabled={!connected}
              >
                <Repeat className="h-5 w-5" />
                <span className="text-sm">Repeat</span>
              </button>
            </div>
          </div>
        </div>

        {/* Volume Control */}
        <div className="mt-8 pt-6 border-t border-white/20">
          <div className="flex items-center space-x-4">
            <Volume2 className="h-5 w-5 text-blue-200" />
            <div className="flex-1">
              <input
                type="range"
                min="0"
                max="1"
                step="0.01"
                value={state.volume}
                onChange={(e) => setVolume(parseFloat(e.target.value))}
                disabled={!connected}
                className="w-full h-2 bg-white/20 rounded-lg appearance-none cursor-pointer slider disabled:opacity-50 disabled:cursor-not-allowed"
              />
            </div>
            <span className="text-sm text-blue-200 w-12">
              {Math.round(state.volume * 100)}%
            </span>
          </div>
        </div>
      </div>

      {/* Queue */}
      <div className="bg-white rounded-xl shadow-lg p-6">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-xl font-bold text-gray-800 flex items-center">
            <List className="h-5 w-5 mr-2 text-purple-600" />
            Coming Up Next
          </h3>
          <span className="text-sm text-gray-500">
            {state.queue.length} songs in queue
          </span>
        </div>

        <div className="space-y-2 max-h-96 overflow-y-auto">
          {state.queue.length === 0 ? (
            <div className="text-center py-8 text-gray-500">
              <List className="h-12 w-12 mx-auto mb-2 opacity-50" />
              <p>Queue is empty</p>
              <p className="text-sm">Add songs from the music library</p>
            </div>
          ) : (
            state.queue.map((song, index) => (
              <div key={song.id} className="flex items-center justify-between p-3 bg-gray-50 rounded-lg hover:bg-gray-100 transition-colors group">
                <div className="flex items-center space-x-3">
                  <div className="w-8 h-8 bg-purple-100 text-purple-600 rounded-full flex items-center justify-center text-sm font-medium">
                    {index + 1}
                  </div>
                  <div>
                    <p className="font-medium text-gray-800">{song.title}</p>
                    <p className="text-sm text-gray-500">{song.artist}</p>
                  </div>
                </div>
                <div className="flex items-center space-x-2">
                  <span className="text-sm text-gray-400">{formatDuration(song.duration)}</span>
                  <button
                    onClick={() => removeFromQueue(song.id)}
                    disabled={!connected}
                    className="opacity-0 group-hover:opacity-100 p-1 text-red-500 hover:bg-red-50 rounded transition-all disabled:opacity-50 disabled:cursor-not-allowed"
                  >
                    ×
                  </button>
                </div>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
}