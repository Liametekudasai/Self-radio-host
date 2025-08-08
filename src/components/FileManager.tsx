import React, { useState, useCallback, useEffect } from 'react';
import { Upload, Folder, Music, Trash2, Download, Search, Grid, List, AlertCircle, CheckCircle } from 'lucide-react';
import { useRadio } from '../context/RadioContext';
import { Song, Playlist } from '../types/radio';

export function FileManager() {
  const { addToQueue, playSong, uploadFile, getSongs, connected } = useRadio();
  const [viewMode, setViewMode] = useState<'grid' | 'list'>('list');
  const [searchTerm, setSearchTerm] = useState('');
  const [selectedFiles, setSelectedFiles] = useState<string[]>([]);
  const [dragActive, setDragActive] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [uploadStatus, setUploadStatus] = useState<string>('');
  const [songs, setSongs] = useState<Song[]>([]);
  const [loading, setLoading] = useState(true);

  // Mock playlists for now
  const [playlists] = useState<Playlist[]>([
    {
      id: 'p1',
      name: 'Morning Mix',
      songs: [],
      createdAt: '2024-01-15',
      updatedAt: '2024-01-15'
    }
  ]);

  // Load songs from backend
  useEffect(() => {
    loadSongs();
  }, [connected]);

  const loadSongs = async () => {
    setLoading(true);
    try {
      const fetchedSongs = await getSongs();
      setSongs(fetchedSongs);
    } catch (error) {
      console.error('Failed to load songs:', error);
    } finally {
      setLoading(false);
    }
  };

  const filteredSongs = songs.filter(song =>
    song.title.toLowerCase().includes(searchTerm.toLowerCase()) ||
    song.artist.toLowerCase().includes(searchTerm.toLowerCase()) ||
    song.filename.toLowerCase().includes(searchTerm.toLowerCase())
  );

  const handleDrag = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === 'dragenter' || e.type === 'dragover') {
      setDragActive(true);
    } else if (e.type === 'dragleave') {
      setDragActive(false);
    }
  }, []);

  const handleDrop = useCallback(async (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);

    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      const files = Array.from(e.dataTransfer.files);
      await handleFileUpload(files);
    }
  }, []);

  const handleFileUpload = async (files: File[]) => {
    if (!connected) {
      setUploadStatus('❌ Not connected to backend');
      return;
    }

    setUploading(true);
    setUploadStatus('📤 Uploading files...');

    let successCount = 0;
    let totalFiles = files.length;

    for (const file of files) {
      // Check if it's an audio file
      const audioTypes = ['audio/mpeg', 'audio/wav', 'audio/ogg', 'audio/m4a', 'audio/mp3'];
      if (!audioTypes.includes(file.type) && !file.name.match(/\.(mp3|wav|ogg|m4a)$/i)) {
        console.warn(`Skipping non-audio file: ${file.name}`);
        continue;
      }

      try {
        const success = await uploadFile(file);
        if (success) {
          successCount++;
          setUploadStatus(`✅ Uploaded ${successCount}/${totalFiles} files`);
        } else {
          setUploadStatus(`❌ Failed to upload ${file.name}`);
        }
      } catch (error) {
        console.error(`Upload failed for ${file.name}:`, error);
        setUploadStatus(`❌ Error uploading ${file.name}`);
      }
    }

    setUploading(false);
    
    if (successCount > 0) {
      setUploadStatus(`✅ Successfully uploaded ${successCount} file(s)`);
      // Reload songs list
      await loadSongs();
    } else {
      setUploadStatus('❌ No files were uploaded');
    }

    // Clear status after 5 seconds
    setTimeout(() => setUploadStatus(''), 5000);
  };

  const handleFileInputChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files) {
      const files = Array.from(e.target.files);
      await handleFileUpload(files);
      e.target.value = ''; // Reset input
    }
  };

  const formatFileSize = (bytes: number) => {
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    if (bytes === 0) return '0 Bytes';
    const i = Math.floor(Math.log(bytes) / Math.log(1024));
    return Math.round(bytes / Math.pow(1024, i) * 100) / 100 + ' ' + sizes[i];
  };

  const formatDuration = (seconds: number) => {
    const mins = Math.floor(seconds / 60);
    const secs = Math.floor(seconds % 60);
    return `${mins}:${secs.toString().padStart(2, '0')}`;
  };

  return (
    <div className="space-y-6">
      {/* Connection Status */}
      {!connected && (
        <div className="bg-red-50 border border-red-200 rounded-xl p-4 flex items-center space-x-3">
          <AlertCircle className="h-5 w-5 text-red-500" />
          <div>
            <p className="text-red-800 font-medium">Backend Connection Lost</p>
            <p className="text-red-600 text-sm">File upload and music management are unavailable</p>
          </div>
        </div>
      )}

      {/* Upload Status */}
      {uploadStatus && (
        <div className={`border rounded-xl p-4 flex items-center space-x-3 ${
          uploadStatus.includes('❌') ? 'bg-red-50 border-red-200' : 'bg-green-50 border-green-200'
        }`}>
          {uploadStatus.includes('❌') ? (
            <AlertCircle className="h-5 w-5 text-red-500" />
          ) : (
            <CheckCircle className="h-5 w-5 text-green-500" />
          )}
          <p className={uploadStatus.includes('❌') ? 'text-red-800' : 'text-green-800'}>
            {uploadStatus}
          </p>
        </div>
      )}

      {/* Upload Area */}
      <div
        className={`border-2 border-dashed rounded-xl p-8 text-center transition-all duration-200 ${
          dragActive
            ? 'border-purple-500 bg-purple-50'
            : connected
            ? 'border-gray-300 hover:border-purple-400 hover:bg-gray-50'
            : 'border-gray-200 bg-gray-50 opacity-50'
        }`}
        onDragEnter={handleDrag}
        onDragLeave={handleDrag}
        onDragOver={handleDrag}
        onDrop={handleDrop}
      >
        <Upload className={`h-12 w-12 mx-auto mb-4 ${connected ? 'text-gray-400' : 'text-gray-300'}`} />
        <h3 className={`text-lg font-semibold mb-2 ${connected ? 'text-gray-700' : 'text-gray-500'}`}>
          Upload Music Files
        </h3>
        <p className={`mb-4 ${connected ? 'text-gray-500' : 'text-gray-400'}`}>
          {connected 
            ? 'Drag and drop your music files here, or click to browse'
            : 'Connect to backend to upload files'
          }
        </p>
        <input
          type="file"
          multiple
          accept=".mp3,.wav,.ogg,.m4a,audio/*"
          className="hidden"
          id="file-upload"
          onChange={handleFileInputChange}
          disabled={!connected || uploading}
        />
        <label
          htmlFor="file-upload"
          className={`inline-flex items-center px-6 py-3 rounded-lg transition-colors ${
            connected && !uploading
              ? 'bg-purple-600 text-white hover:bg-purple-700 cursor-pointer'
              : 'bg-gray-400 text-gray-200 cursor-not-allowed'
          }`}
        >
          <Upload className="h-5 w-5 mr-2" />
          {uploading ? 'Uploading...' : 'Browse Files'}
        </label>
      </div>

      {/* Controls */}
      <div className="bg-white rounded-xl shadow-lg p-6">
        <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between space-y-4 sm:space-y-0">
          <div className="flex items-center space-x-4">
            <div className="relative">
              <Search className="h-5 w-5 text-gray-400 absolute left-3 top-1/2 transform -translate-y-1/2" />
              <input
                type="text"
                placeholder="Search music files..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                className="pl-10 pr-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-purple-500 focus:border-transparent"
              />
            </div>
            <button
              onClick={loadSongs}
              disabled={!connected || loading}
              className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:bg-gray-400 disabled:cursor-not-allowed transition-colors"
            >
              {loading ? 'Loading...' : 'Refresh'}
            </button>
          </div>

          <div className="flex items-center space-x-2">
            <button
              onClick={() => setViewMode('list')}
              className={`p-2 rounded-lg transition-colors ${
                viewMode === 'list' ? 'bg-purple-100 text-purple-600' : 'text-gray-400 hover:text-gray-600'
              }`}
            >
              <List className="h-5 w-5" />
            </button>
            <button
              onClick={() => setViewMode('grid')}
              className={`p-2 rounded-lg transition-colors ${
                viewMode === 'grid' ? 'bg-purple-100 text-purple-600' : 'text-gray-400 hover:text-gray-600'
              }`}
            >
              <Grid className="h-5 w-5" />
            </button>
          </div>
        </div>
      </div>

      {/* Playlists */}
      <div className="bg-white rounded-xl shadow-lg p-6">
        <h3 className="text-xl font-bold text-gray-800 mb-4 flex items-center">
          <Folder className="h-5 w-5 mr-2 text-orange-500" />
          Playlists
        </h3>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {playlists.map((playlist) => (
            <div key={playlist.id} className="bg-gradient-to-br from-orange-100 to-yellow-100 rounded-lg p-4 hover:shadow-md transition-shadow">
              <div className="flex items-center justify-between mb-2">
                <h4 className="font-semibold text-gray-800">{playlist.name}</h4>
                <button className="text-gray-400 hover:text-red-500">
                  <Trash2 className="h-4 w-4" />
                </button>
              </div>
              <p className="text-sm text-gray-600 mb-3">{playlist.songs.length} songs</p>
              <button className="w-full px-3 py-2 bg-orange-500 text-white rounded-lg text-sm hover:bg-orange-600 transition-colors">
                Play Playlist
              </button>
            </div>
          ))}
          <div className="border-2 border-dashed border-gray-300 rounded-lg p-4 flex items-center justify-center hover:border-purple-400 transition-colors cursor-pointer">
            <div className="text-center text-gray-500">
              <Folder className="h-8 w-8 mx-auto mb-2" />
              <p className="text-sm">Create Playlist</p>
            </div>
          </div>
        </div>
      </div>

      {/* Music Files */}
      <div className="bg-white rounded-xl shadow-lg p-6">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-xl font-bold text-gray-800 flex items-center">
            <Music className="h-5 w-5 mr-2 text-purple-600" />
            Music Library
          </h3>
          <span className="text-sm text-gray-500">
            {filteredSongs.length} files
          </span>
        </div>

        {loading ? (
          <div className="text-center py-12">
            <div className="spinner mx-auto mb-4"></div>
            <p className="text-gray-500">Loading music library...</p>
          </div>
        ) : viewMode === 'list' ? (
          <div className="space-y-2">
            {filteredSongs.map((song) => (
              <div key={song.id} className="flex items-center justify-between p-3 hover:bg-gray-50 rounded-lg group transition-colors">
                <div className="flex items-center space-x-3">
                  <div className="w-10 h-10 bg-purple-100 rounded-lg flex items-center justify-center">
                    <Music className="h-5 w-5 text-purple-600" />
                  </div>
                  <div>
                    <p className="font-medium text-gray-800">{song.title}</p>
                    <p className="text-sm text-gray-500">{song.artist} • {song.filename}</p>
                  </div>
                </div>
                <div className="flex items-center space-x-2">
                  <span className="text-sm text-gray-400">{formatDuration(song.duration)}</span>
                  <div className="opacity-0 group-hover:opacity-100 flex items-center space-x-1 transition-opacity">
                    <button
                      onClick={() => playSong(song)}
                      disabled={!connected}
                      className="p-2 text-green-600 hover:bg-green-50 rounded-lg transition-colors disabled:text-gray-400 disabled:cursor-not-allowed"
                      title="Play Now"
                    >
                      <span className="text-sm">▶</span>
                    </button>
                    <button
                      onClick={() => addToQueue(song)}
                      disabled={!connected}
                      className="p-2 text-purple-600 hover:bg-purple-50 rounded-lg transition-colors disabled:text-gray-400 disabled:cursor-not-allowed"
                      title="Add to Queue"
                    >
                      <span className="text-sm">+</span>
                    </button>
                    <button 
                      className="p-2 text-blue-600 hover:bg-blue-50 rounded-lg transition-colors" 
                      title="Download"
                      disabled
                    >
                      <Download className="h-4 w-4" />
                    </button>
                    <button 
                      className="p-2 text-red-600 hover:bg-red-50 rounded-lg transition-colors" 
                      title="Delete"
                      disabled
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 xl:grid-cols-5 gap-4">
            {filteredSongs.map((song) => (
              <div key={song.id} className="bg-gray-50 rounded-lg p-4 hover:shadow-md transition-shadow group">
                <div className="w-full aspect-square bg-purple-100 rounded-lg flex items-center justify-center mb-3">
                  <Music className="h-8 w-8 text-purple-600" />
                </div>
                <h4 className="font-medium text-gray-800 text-sm mb-1 truncate">{song.title}</h4>
                <p className="text-xs text-gray-500 mb-2 truncate">{song.artist}</p>
                <div className="flex items-center justify-between">
                  <span className="text-xs text-gray-400">{formatDuration(song.duration)}</span>
                  <div className="opacity-0 group-hover:opacity-100 flex items-center space-x-1 transition-opacity">
                    <button
                      onClick={() => playSong(song)}
                      disabled={!connected}
                      className="p-1 text-green-600 hover:bg-green-50 rounded transition-colors disabled:text-gray-400"
                    >
                      <span className="text-xs">▶</span>
                    </button>
                    <button
                      onClick={() => addToQueue(song)}
                      disabled={!connected}
                      className="p-1 text-purple-600 hover:bg-purple-50 rounded transition-colors disabled:text-gray-400"
                    >
                      <span className="text-xs">+</span>
                    </button>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}

        {!loading && filteredSongs.length === 0 && (
          <div className="text-center py-12 text-gray-500">
            <Music className="h-16 w-16 mx-auto mb-4 opacity-50" />
            <p className="text-lg mb-2">No music files found</p>
            <p className="text-sm">
              {searchTerm ? 'Try adjusting your search terms' : connected ? 'Upload some music files to get started' : 'Connect to backend to load music files'}
            </p>
          </div>
        )}
      </div>
    </div>
  );
}