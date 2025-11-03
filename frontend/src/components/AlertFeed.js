import React from 'react';
import { useAlertsStore } from '../store/alertsStore';
import { Link } from 'react-router-dom';

const AlertFeed = () => {
  const { alerts, isLoading } = useAlertsStore();

  // Helper function to determine severity color
  const getSeverityColor = (severity) => {
    switch (severity) {
      case 'critical':
        return 'bg-red-100 border-red-500 text-red-800 dark:bg-red-900 dark:text-red-200';
      case 'high':
        return 'bg-orange-100 border-orange-500 text-orange-800 dark:bg-orange-900 dark:text-orange-200';
      case 'medium':
        return 'bg-yellow-100 border-yellow-500 text-yellow-800 dark:bg-yellow-900 dark:text-yellow-200';
      case 'low':
        return 'bg-blue-100 border-blue-500 text-blue-800 dark:bg-blue-900 dark:text-blue-200';
      default:
        return 'bg-gray-100 border-gray-500 text-gray-800 dark:bg-gray-800 dark:text-gray-200';
    }
  };

  // Format timestamp
  const formatTime = (timestamp) => {
    try {
      const date = new Date(timestamp);
      return date.toLocaleTimeString();
    } catch (e) {
      return 'Unknown time';
    }
  };

  if (isLoading) {
    return (
      <div className="flex justify-center items-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-t-2 border-b-2 border-blue-500"></div>
      </div>
    );
  }

  if (!alerts || alerts.length === 0) {
    return (
      <div className="text-center py-8 text-gray-500 dark:text-gray-400">
        No alerts detected yet. The system is monitoring for threats.
      </div>
    );
  }

  return (
    <div className="overflow-y-auto max-h-[calc(100vh-200px)]">
      {alerts.map((alert) => (
        <div 
          key={alert.id} 
          className={`mb-3 p-3 border-l-4 rounded-md shadow-sm ${getSeverityColor(alert.severity)}`}
        >
          <div className="flex justify-between items-start">
            <h3 className="font-semibold">
              {alert.attack_type?.replace('_', ' ').toUpperCase() || 'Unknown Alert'}
            </h3>
            <span className="text-xs">{formatTime(alert.timestamp)}</span>
          </div>
          
          <div className="mt-1 text-sm">
            <p>
              <span className="font-medium">Source:</span> {alert.source_ip || 'Unknown'}
            </p>
            <p>
              <span className="font-medium">Target:</span> {alert.target || 'Unknown'}
            </p>
            {alert.mitre && (
              <p>
                <span className="font-medium">MITRE:</span> {alert.mitre.technique_id} - {alert.mitre.technique}
              </p>
            )}
          </div>
          
          <div className="mt-2 flex justify-between items-center">
            <div>
              <span className="inline-block px-2 py-1 text-xs font-semibold rounded-full bg-opacity-50 mr-2 uppercase">
                {alert.severity || 'unknown'}
              </span>
              {alert.threat_score && (
                <span className="inline-block px-2 py-1 text-xs font-semibold rounded-full bg-opacity-50">
                  Score: {(alert.threat_score * 100).toFixed(0)}%
                </span>
              )}
            </div>
            <Link 
              to={`/investigations/${alert.id}`} 
              className="text-blue-600 hover:text-blue-800 dark:text-blue-400 dark:hover:text-blue-300 text-sm"
            >
              Details →
            </Link>
          </div>
        </div>
      ))}
    </div>
  );
};

export default AlertFeed;