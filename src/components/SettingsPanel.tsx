import React, { useState, useEffect } from 'react';
import { Settings, Radio, Volume2, Mic, Server, Download, Trash2, Zap, ZapOff } from 'lucide-react';
import { useRadio } from '../context/RadioContext';
import { Announcement } from '../types/radio';

export function SettingsPanel() {
  const { settings, updateSettings, connected } = useRadio();
  const [announcements, setAnnouncements] = useState<Announcement[]>([
    {
      id: '1',
      text: 'Welcome to RadioLiro, your personal radio station!',
      enabled: true
    },
    {
      id: '2',
      text: 'You are listening to the best music selection.',
      enabled: true
    }
  ]);
  const [newAnnouncement, setNewAnnouncement] = useState('');
  const [fmStatus, setFmStatus] = useState({ available: false, transmitting: false, frequency: 87.6 });
  const [fmFrequency, setFmFrequency] = useState(87.6);

  const handleSettingChange = (key: keyof typeof settings, value: any) => {
    updateSettings({ [key]: value });
  };

  // Check FM transmitter status
  useEffect(() => {
    if (connected) {
      checkFmStatus();
    }
  }, [connected]);

  const checkFmStatus = async () => {
    try {
      const response = await fetch(`${getBackendUrl()}/api/fm/status`);
      if (response.ok) {
        const status = await response.json();
        setFmStatus(status);
        setFmFrequency(status.frequency || 87.6);
      }
    } catch (error) {
      console.error('Failed to check FM status:', error);
    }
  };

  const getBackendUrl = () => {
    const protocol = window.location.protocol === 'https:' ? 'https:' : 'http:';
    const hostname = window.location.hostname;
    return `${protocol}//${hostname}:5000`;
  };

  const startFmTransmission = async () => {
    try {
      const response = await fetch(`${getBackendUrl()}/api/fm/start`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          frequency: fmFrequency,
          station_name: settings.radioName
        })
      });

      if (response.ok) {
        setFmStatus(prev => ({ ...prev, transmitting: true }));
        alert(`FM transmission started on ${fmFrequency} MHz`);
      } else {
        const error = await response.json();
        alert(`Failed to start FM transmission: ${error.error}`);
      }
    } catch (error) {
      alert(`Error starting FM transmission: ${error}`);
    }
  };

  const stopFmTransmission = async () => {
    try {
      const response = await fetch(`${getBackendUrl()}/api/fm/stop`, {
        method: 'POST'
      });

      if (response.ok) {
        setFmStatus(prev => ({ ...prev, transmitting: false }));
        alert('FM transmission stopped');
      } else {
        const error = await response.json();
        alert(`Failed to stop FM transmission: ${error.error}`);
      }
    } catch (error) {
      alert(`Error stopping FM transmission: ${error}`);
    }
  };

  const addAnnouncement = () => {
    if (newAnnouncement.trim()) {
      const announcement: Announcement = {
        id: Date.now().toString(),
        text: newAnnouncement.trim(),
        enabled: true
      };
      setAnnouncements([...announcements, announcement]);
      setNewAnnouncement('');
    }
  };

  const toggleAnnouncement = (id: string) => {
    setAnnouncements(announcements.map(ann =>
      ann.id === id ? { ...ann, enabled: !ann.enabled } : ann
    ));
  };

  const deleteAnnouncement = (id: string) => {
    setAnnouncements(announcements.filter(ann => ann.id !== id));
  };

  return (
    <div className="space-y-6">
      {/* Radio Configuration */}
      <div className="bg-white rounded-xl shadow-lg p-6">
        <h3 className="text-xl font-bold text-gray-800 mb-6 flex items-center">
          <Radio className="h-5 w-5 mr-2 text-purple-600" />
          Radio Configuration
        </h3>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Radio Station Name
            </label>
            <input
              type="text"
              value={settings.radioName}
              onChange={(e) => handleSettingChange('radioName', e.target.value)}
              className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-purple-500 focus:border-transparent"
              placeholder="Enter radio name"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Streaming Port
            </label>
            <input
              type="number"
              value={settings.streamingPort}
              onChange={(e) => handleSettingChange('streamingPort', parseInt(e.target.value))}
              className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-purple-500 focus:border-transparent"
              placeholder="8080"
            />
          </div>
        </div>
      </div>

      {/* FM Transmitter */}
      <div className="bg-white rounded-xl shadow-lg p-6">
        <h3 className="text-xl font-bold text-gray-800 mb-6 flex items-center">
          <Radio className="h-5 w-5 mr-2 text-red-600" />
          FM Transmitter
          {fmStatus.available && (
            <span className={`ml-2 px-2 py-1 text-xs rounded-full ${
              fmStatus.transmitting ? 'bg-red-100 text-red-800' : 'bg-gray-100 text-gray-800'
            }`}>
              {fmStatus.transmitting ? 'ON AIR' : 'OFF'}
            </span>
          )}
        </h3>

        {!fmStatus.available ? (
          <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-4">
            <p className="text-yellow-800 font-medium">FM Transmitter Not Available</p>
            <p className="text-yellow-700 text-sm mt-1">
              To enable FM transmission, run: <code className="bg-yellow-200 px-1 rounded">./install_fm_transmitter.sh</code>
            </p>
            <p className="text-yellow-700 text-sm mt-1">
              ⚠️ Check local regulations before transmitting!
            </p>
          </div>
        ) : (
          <div className="space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  FM Frequency (MHz)
                </label>
                <input
                  type="number"
                  min="87.5"
                  max="108.0"
                  step="0.1"
                  value={fmFrequency}
                  onChange={(e) => setFmFrequency(parseFloat(e.target.value))}
                  disabled={fmStatus.transmitting}
                  className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-red-500 focus:border-transparent disabled:bg-gray-100"
                />
              </div>
              
              <div className="flex items-end">
                {fmStatus.transmitting ? (
                  <button
                    onClick={stopFmTransmission}
                    className="w-full px-4 py-2 bg-red-600 text-white rounded-lg hover:bg-red-700 transition-colors flex items-center justify-center"
                  >
                    <ZapOff className="h-4 w-4 mr-2" />
                    Stop FM Transmission
                  </button>
                ) : (
                  <button
                    onClick={startFmTransmission}
                    disabled={!connected}
                    className="w-full px-4 py-2 bg-red-600 text-white rounded-lg hover:bg-red-700 transition-colors flex items-center justify-center disabled:bg-gray-400"
                  >
                    <Zap className="h-4 w-4 mr-2" />
                    Start FM Transmission
                  </button>
                )}
              </div>
            </div>

            <div className="bg-red-50 border border-red-200 rounded-lg p-4">
              <p className="text-red-800 font-medium">⚠️ Legal Notice</p>
              <p className="text-red-700 text-sm mt-1">
                FM transmission may be regulated in your area. Use only for personal/educational purposes and check local laws.
              </p>
            </div>

            {fmStatus.transmitting && (
              <div className="bg-green-50 border border-green-200 rounded-lg p-4">
                <p className="text-green-800 font-medium">📻 Broadcasting Live</p>
                <p className="text-green-700 text-sm mt-1">
                  Your radio station is now broadcasting on {fmFrequency} MHz FM
                </p>
                <p className="text-green-700 text-sm">
                  Tune your FM radio to {fmFrequency} to listen!
                </p>
              </div>
            )}
          </div>
        )}
      </div>

      {/* Audio Settings */}
      <div className="bg-white rounded-xl shadow-lg p-6">
        <h3 className="text-xl font-bold text-gray-800 mb-6 flex items-center">
          <Volume2 className="h-5 w-5 mr-2 text-blue-600" />
          Audio Settings
        </h3>

        <div className="space-y-6">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Master Volume: {settings.volume}%
            </label>
            <input
              type="range"
              min="0"
              max="100"
              value={settings.volume}
              onChange={(e) => handleSettingChange('volume', parseInt(e.target.value))}
              className="w-full h-2 bg-gray-200 rounded-lg appearance-none cursor-pointer slider"
            />
          </div>

          <div className="flex items-center justify-between">
            <div>
              <h4 className="font-medium text-gray-800">Auto-play Next Song</h4>
              <p className="text-sm text-gray-500">Automatically play the next song in queue</p>
            </div>
            <label className="relative inline-flex items-center cursor-pointer">
              <input
                type="checkbox"
                checked={settings.autoPlayNext}
                onChange={(e) => handleSettingChange('autoPlayNext', e.target.checked)}
                className="sr-only peer"
              />
              <div className="w-11 h-6 bg-gray-200 peer-focus:outline-none peer-focus:ring-4 peer-focus:ring-purple-300 rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-purple-600"></div>
            </label>
          </div>
        </div>
      </div>

      {/* TTS Settings */}
      <div className="bg-white rounded-xl shadow-lg p-6">
        <h3 className="text-xl font-bold text-gray-800 mb-6 flex items-center">
          <Mic className="h-5 w-5 mr-2 text-green-600" />
          Text-to-Speech Settings
        </h3>

        <div className="space-y-6">
          <div className="flex items-center justify-between">
            <div>
              <h4 className="font-medium text-gray-800">Enable TTS Announcements</h4>
              <p className="text-sm text-gray-500">Use Piper TTS for radio announcements</p>
            </div>
            <label className="relative inline-flex items-center cursor-pointer">
              <input
                type="checkbox"
                checked={settings.ttsEnabled}
                onChange={(e) => handleSettingChange('ttsEnabled', e.target.checked)}
                className="sr-only peer"
              />
              <div className="w-11 h-6 bg-gray-200 peer-focus:outline-none peer-focus:ring-4 peer-focus:ring-green-300 rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-green-600"></div>
            </label>
          </div>

          {settings.ttsEnabled && (
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                TTS Volume: {settings.ttsVolume}%
              </label>
              <input
                type="range"
                min="0"
                max="100"
                value={settings.ttsVolume}
                onChange={(e) => handleSettingChange('ttsVolume', parseInt(e.target.value))}
                className="w-full h-2 bg-gray-200 rounded-lg appearance-none cursor-pointer slider"
              />
            </div>
          )}
        </div>
      </div>

      {/* Announcements Management */}
      {settings.ttsEnabled && (
        <div className="bg-white rounded-xl shadow-lg p-6">
          <h3 className="text-xl font-bold text-gray-800 mb-6 flex items-center">
            <Mic className="h-5 w-5 mr-2 text-orange-600" />
            Announcements
          </h3>

          <div className="mb-6">
            <div className="flex space-x-2">
              <input
                type="text"
                value={newAnnouncement}
                onChange={(e) => setNewAnnouncement(e.target.value)}
                placeholder="Enter new announcement text..."
                className="flex-1 px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-orange-500 focus:border-transparent"
              />
              <button
                onClick={addAnnouncement}
                className="px-6 py-2 bg-orange-600 text-white rounded-lg hover:bg-orange-700 transition-colors"
              >
                Add
              </button>
            </div>
          </div>

          <div className="space-y-3">
            {announcements.map((announcement) => (
              <div key={announcement.id} className="flex items-center justify-between p-4 bg-gray-50 rounded-lg">
                <div className="flex items-center space-x-3">
                  <label className="relative inline-flex items-center cursor-pointer">
                    <input
                      type="checkbox"
                      checked={announcement.enabled}
                      onChange={() => toggleAnnouncement(announcement.id)}
                      className="sr-only peer"
                    />
                    <div className="w-9 h-5 bg-gray-200 peer-focus:outline-none peer-focus:ring-4 peer-focus:ring-orange-300 rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-4 after:w-4 after:transition-all peer-checked:bg-orange-600"></div>
                  </label>
                  <p className={`${announcement.enabled ? 'text-gray-800' : 'text-gray-400'}`}>
                    {announcement.text}
                  </p>
                </div>
                <button
                  onClick={() => deleteAnnouncement(announcement.id)}
                  className="p-2 text-red-500 hover:bg-red-50 rounded-lg transition-colors"
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* System Status */}
      <div className="bg-white rounded-xl shadow-lg p-6">
        <h3 className="text-xl font-bold text-gray-800 mb-6 flex items-center">
          <Server className="h-5 w-5 mr-2 text-indigo-600" />
          System Status
        </h3>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <span className="text-gray-600">Backend Status</span>
              <div className="flex items-center space-x-2">
                <div className={`w-2 h-2 rounded-full ${connected ? 'bg-green-400' : 'bg-red-400'}`}></div>
                <span className={`text-sm ${connected ? 'text-green-600' : 'text-red-600'}`}>
                  {connected ? 'Connected' : 'Disconnected'}
                </span>
              </div>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-gray-600">Audio Engine</span>
              <div className="flex items-center space-x-2">
                <div className={`w-2 h-2 rounded-full ${connected ? 'bg-green-400' : 'bg-gray-400'}`}></div>
                <span className={`text-sm ${connected ? 'text-green-600' : 'text-gray-500'}`}>
                  {connected ? 'Running' : 'Offline'}
                </span>
              </div>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-gray-600">FM Transmitter</span>
              <div className="flex items-center space-x-2">
                <div className={`w-2 h-2 rounded-full ${
                  fmStatus.available ? (fmStatus.transmitting ? 'bg-red-400' : 'bg-green-400') : 'bg-gray-400'
                }`}></div>
                <span className={`text-sm ${
                  fmStatus.available ? (fmStatus.transmitting ? 'text-red-600' : 'text-green-600') : 'text-gray-500'
                }`}>
                  {fmStatus.available ? (fmStatus.transmitting ? 'Broadcasting' : 'Ready') : 'Not Available'}
                </span>
              </div>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-gray-600">TTS Engine</span>
              <div className="flex items-center space-x-2">
                <div className={`w-2 h-2 rounded-full ${settings.ttsEnabled ? 'bg-green-400' : 'bg-gray-400'}`}></div>
                <span className={`text-sm ${settings.ttsEnabled ? 'text-green-600' : 'text-gray-500'}`}>
                  {settings.ttsEnabled ? 'Enabled' : 'Disabled'}
                </span>
              </div>
            </div>
          </div>

          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <span className="text-gray-600">Storage Used</span>
              <span className="text-sm text-gray-800">2.3 GB / 16 GB</span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-gray-600">Music Files</span>
              <span className="text-sm text-gray-800">142 files</span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-gray-600">Playlists</span>
              <span className="text-sm text-gray-800">8 playlists</span>
            </div>
            {fmStatus.transmitting && (
              <div className="flex items-center justify-between">
                <span className="text-gray-600">FM Frequency</span>
                <span className="text-sm text-red-600 font-medium">{fmStatus.frequency} MHz</span>
              </div>
            )}
          </div>
        </div>

        <div className="mt-6 pt-6 border-t border-gray-200">
          <div className="flex space-x-4">
            <button className="flex items-center space-x-2 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors">
              <Download className="h-4 w-4" />
              <span>Export Settings</span>
            </button>
            <button className="flex items-center space-x-2 px-4 py-2 border border-gray-300 text-gray-700 rounded-lg hover:bg-gray-50 transition-colors">
              <Settings className="h-4 w-4" />
              <span>Reset to Defaults</span>
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}