import React from 'react';
import { Radio, Settings, Music, FolderOpen, Wifi, WifiOff } from 'lucide-react';
import { useRadio } from '../context/RadioContext';

interface HeaderProps {
  currentView: string;
  onViewChange: (view: string) => void;
}

export function Header({ currentView, onViewChange }: HeaderProps) {
  const { state, settings, connected } = useRadio();

  const navItems = [
    { id: 'dashboard', label: 'Dashboard', icon: Radio },
    { id: 'music', label: 'Music Library', icon: Music },
    { id: 'files', label: 'File Manager', icon: FolderOpen },
    { id: 'settings', label: 'Settings', icon: Settings }
  ];

  return (
    <header className="bg-gradient-to-r from-purple-900 via-blue-900 to-indigo-900 text-white shadow-2xl">
      <div className="container mx-auto px-6 py-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-4">
            <div className="flex items-center space-x-3">
              <div className="relative">
                <Radio className="h-8 w-8 text-yellow-400" />
                {state.isPlaying && connected && (
                  <div className="absolute -top-1 -right-1 w-3 h-3 bg-red-500 rounded-full animate-pulse"></div>
                )}
              </div>
              <div>
                <h1 className="text-2xl font-bold bg-gradient-to-r from-yellow-400 to-orange-400 bg-clip-text text-transparent">
                  {settings.radioName}
                </h1>
                <p className="text-sm text-blue-200">Self Radio Host</p>
              </div>
            </div>
            
            {/* Connection Status */}
            <div className="flex items-center space-x-2">
              {connected ? (
                <>
                  <Wifi className="h-4 w-4 text-green-400" />
                  <span className="text-xs text-green-400">Connected</span>
                </>
              ) : (
                <>
                  <WifiOff className="h-4 w-4 text-red-400" />
                  <span className="text-xs text-red-400">Disconnected</span>
                </>
              )}
            </div>
          </div>

          <nav className="flex space-x-1">
            {navItems.map((item) => {
              const IconComponent = item.icon;
              return (
                <button
                  key={item.id}
                  onClick={() => onViewChange(item.id)}
                  className={`flex items-center space-x-2 px-4 py-2 rounded-lg transition-all duration-200 ${
                    currentView === item.id
                      ? 'bg-white/20 text-white shadow-lg'
                      : 'text-blue-200 hover:bg-white/10 hover:text-white'
                  }`}
                >
                  <IconComponent className="h-5 w-5" />
                  <span className="hidden md:inline">{item.label}</span>
                </button>
              );
            })}
          </nav>
        </div>

        {state.currentSong && (
          <div className="mt-4 pt-4 border-t border-white/20">
            <div className="flex items-center justify-between">
              <div className="flex items-center space-x-4">
                <div className="w-12 h-12 bg-gradient-to-r from-purple-500 to-pink-500 rounded-lg flex items-center justify-center">
                  <Music className="h-6 w-6" />
                </div>
                <div>
                  <p className="font-semibold text-white">Now Playing</p>
                  <p className="text-blue-200">{state.currentSong.title} - {state.currentSong.artist}</p>
                </div>
              </div>
              <div className="flex items-center space-x-2">
                <div className={`w-2 h-2 rounded-full ${
                  connected && state.isPlaying ? 'bg-green-400 animate-pulse' : 'bg-gray-400'
                }`}></div>
                <span className="text-sm text-blue-200">
                  {connected ? (state.isPlaying ? 'ON AIR' : 'PAUSED') : 'OFFLINE'}
                </span>
              </div>
            </div>
          </div>
        )}
      </div>
    </header>
  );
}