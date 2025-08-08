import React, { useState } from 'react';
import { RadioProvider } from './context/RadioContext';
import { Header } from './components/Header';
import { NowPlayingDashboard } from './components/NowPlayingDashboard';
import { FileManager } from './components/FileManager';
import { SettingsPanel } from './components/SettingsPanel';

function App() {
  const [currentView, setCurrentView] = useState('dashboard');

  const renderCurrentView = () => {
    switch (currentView) {
      case 'dashboard':
        return <NowPlayingDashboard />;
      case 'music':
      case 'files':
        return <FileManager />;
      case 'settings':
        return <SettingsPanel />;
      default:
        return <NowPlayingDashboard />;
    }
  };

  return (
    <RadioProvider>
      <div className="min-h-screen bg-gray-100">
        <Header currentView={currentView} onViewChange={setCurrentView} />
        <main className="container mx-auto px-6 py-8">
          {renderCurrentView()}
        </main>
      </div>
    </RadioProvider>
  );
}

export default App;