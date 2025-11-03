import React, { useState, useEffect } from 'react';
import { useAlertsStore } from '../store/alertsStore';
import axios from 'axios';

const API_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';

const StatsPanel = () => {
  const { alerts } = useAlertsStore();
  const [stats, setStats] = useState({
    totalAlerts: 0,
    criticalAlerts: 0,
    highAlerts: 0,
    mediumAlerts: 0,
    lowAlerts: 0,
    agentsStatus: {},
    lastUpdated: new Date()
  });

  // Calculate stats from alerts
  useEffect(() => {
    if (!alerts) return;
    
    const criticalAlerts = alerts.filter(a => a.severity === 'critical').length;
    const highAlerts = alerts.filter(a => a.severity === 'high').length;
    const mediumAlerts = alerts.filter(a => a.severity === 'medium').length;
    const lowAlerts = alerts.filter(a => a.severity === 'low').length;
    
    setStats(prev => ({
      ...prev,
      totalAlerts: alerts.length,
      criticalAlerts,
      highAlerts,
      mediumAlerts,
      lowAlerts,
      lastUpdated: new Date()
    }));
  }, [alerts]);

  // Fetch agent status
  useEffect(() => {
    const fetchAgentStatus = async () => {
      try {
        const token = localStorage.getItem('token');
        if (!token) return;
        
        const response = await axios.get(`${API_URL}/agents/status`, {
          headers: { Authorization: `Bearer ${token}` }
        });
        
        setStats(prev => ({
          ...prev,
          agentsStatus: response.data,
          lastUpdated: new Date()
        }));
      } catch (error) {
        console.error('Failed to fetch agent status:', error);
      }
    };
    
    fetchAgentStatus();
    const interval = setInterval(fetchAgentStatus, 30000); // Update every 30 seconds
    
    return () => clearInterval(interval);
  }, []);

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
      {/* Total Alerts */}
      <div className="bg-white dark:bg-gray-800 rounded-lg shadow-md p-4">
        <div className="flex items-center">
          <div className="p-3 rounded-full bg-blue-100 dark:bg-blue-900 mr-4">
            <svg className="w-6 h-6 text-blue-500 dark:text-blue-300" fill="none" stroke="currentColor" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"></path>
            </svg>
          </div>
          <div>
            <p className="text-sm font-medium text-gray-600 dark:text-gray-400">Total Alerts</p>
            <p className="text-lg font-semibold text-gray-800 dark:text-white">{stats.totalAlerts}</p>
          </div>
        </div>
      </div>
      
      {/* Critical Alerts */}
      <div className="bg-white dark:bg-gray-800 rounded-lg shadow-md p-4">
        <div className="flex items-center">
          <div className="p-3 rounded-full bg-red-100 dark:bg-red-900 mr-4">
            <svg className="w-6 h-6 text-red-500 dark:text-red-300" fill="none" stroke="currentColor" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"></path>
            </svg>
          </div>
          <div>
            <p className="text-sm font-medium text-gray-600 dark:text-gray-400">Critical Alerts</p>
            <p className="text-lg font-semibold text-red-600 dark:text-red-400">{stats.criticalAlerts}</p>
          </div>
        </div>
      </div>
      
      {/* High Alerts */}
      <div className="bg-white dark:bg-gray-800 rounded-lg shadow-md p-4">
        <div className="flex items-center">
          <div className="p-3 rounded-full bg-orange-100 dark:bg-orange-900 mr-4">
            <svg className="w-6 h-6 text-orange-500 dark:text-orange-300" fill="none" stroke="currentColor" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"></path>
            </svg>
          </div>
          <div>
            <p className="text-sm font-medium text-gray-600 dark:text-gray-400">High Alerts</p>
            <p className="text-lg font-semibold text-orange-600 dark:text-orange-400">{stats.highAlerts}</p>
          </div>
        </div>
      </div>
      
      {/* Agent Status */}
      <div className="bg-white dark:bg-gray-800 rounded-lg shadow-md p-4">
        <div className="flex items-center">
          <div className="p-3 rounded-full bg-green-100 dark:bg-green-900 mr-4">
            <svg className="w-6 h-6 text-green-500 dark:text-green-300" fill="none" stroke="currentColor" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z"></path>
            </svg>
          </div>
          <div>
            <p className="text-sm font-medium text-gray-600 dark:text-gray-400">Agents Active</p>
            <p className="text-lg font-semibold text-green-600 dark:text-green-400">
              {Object.values(stats.agentsStatus).filter(status => status === 'running').length}/6
            </p>
          </div>
        </div>
      </div>
    </div>
  );
};

export default StatsPanel;