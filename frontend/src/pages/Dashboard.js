import React, { useEffect } from 'react';
import { useAlertsStore } from '../store/alertsStore';
import AlertFeed from '../components/AlertFeed';
import NetworkMap from '../components/NetworkMap';
import StatsPanel from '../components/StatsPanel';

const Dashboard = () => {
  const { fetchAlerts, initSocket, disconnectSocket } = useAlertsStore();

  useEffect(() => {
    // Fetch initial alerts
    fetchAlerts();
    
    // Initialize WebSocket connection
    const socket = initSocket();
    
    // Cleanup on unmount
    return () => {
      disconnectSocket();
    };
  }, [fetchAlerts, initSocket, disconnectSocket]);

  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
      <div className="lg:col-span-2">
        <h1 className="text-2xl font-bold mb-4 text-gray-800 dark:text-white">Neural Fortress Live Dashboard</h1>
        
        {/* Stats Panel */}
        <div className="mb-6">
          <StatsPanel />
        </div>
        
        {/* Network Map */}
        <div className="bg-white dark:bg-gray-800 rounded-lg shadow-md p-4 mb-6">
          <h2 className="text-xl font-semibold mb-4 text-gray-700 dark:text-gray-200">Network Activity Map</h2>
          <div className="h-96">
            <NetworkMap />
          </div>
        </div>
      </div>
      
      {/* Alert Feed */}
      <div className="lg:col-span-1">
        <div className="bg-white dark:bg-gray-800 rounded-lg shadow-md p-4 h-full">
          <h2 className="text-xl font-semibold mb-4 text-gray-700 dark:text-gray-200">Live Alert Feed</h2>
          <AlertFeed />
        </div>
      </div>
    </div>
  );
};

export default Dashboard;