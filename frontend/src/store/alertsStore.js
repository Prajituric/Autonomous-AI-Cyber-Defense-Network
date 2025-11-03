import { create } from 'zustand';
import axios from 'axios';
import { io } from 'socket.io-client';

const API_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';

export const useAlertsStore = create((set, get) => ({
  alerts: [],
  selectedAlert: null,
  isLoading: false,
  error: null,
  socket: null,
  
  // Initialize WebSocket connection
  initSocket: () => {
    const token = localStorage.getItem('token');
    if (!token) return;
    
    const socket = io(`${API_URL}`, {
      path: '/socket.io',
      auth: {
        token
      }
    });
    
    socket.on('connect', () => {
      console.log('Connected to WebSocket');
    });
    
    socket.on('new_alert', (alert) => {
      set((state) => ({
        alerts: [alert, ...state.alerts].slice(0, 100) // Keep last 100 alerts
      }));
    });
    
    socket.on('disconnect', () => {
      console.log('Disconnected from WebSocket');
    });
    
    set({ socket });
    
    return socket;
  },
  
  // Disconnect WebSocket
  disconnectSocket: () => {
    const { socket } = get();
    if (socket) {
      socket.disconnect();
      set({ socket: null });
    }
  },
  
  // Fetch alerts from API
  fetchAlerts: async (params = {}) => {
    set({ isLoading: true, error: null });
    
    try {
      const token = localStorage.getItem('token');
      if (!token) {
        set({ isLoading: false, error: 'Not authenticated' });
        return [];
      }
      
      const response = await axios.get(`${API_URL}/alerts`, {
        headers: { Authorization: `Bearer ${token}` },
        params
      });
      
      set({ alerts: response.data, isLoading: false });
      return response.data;
    } catch (error) {
      set({
        error: error.response?.data?.detail || 'Failed to fetch alerts',
        isLoading: false
      });
      return [];
    }
  },
  
  // Fetch a single alert by ID
  fetchAlertById: async (id) => {
    set({ isLoading: true, error: null });
    
    try {
      const token = localStorage.getItem('token');
      if (!token) {
        set({ isLoading: false, error: 'Not authenticated' });
        return null;
      }
      
      const response = await axios.get(`${API_URL}/alerts/${id}`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      
      set({ selectedAlert: response.data, isLoading: false });
      return response.data;
    } catch (error) {
      set({
        error: error.response?.data?.detail || 'Failed to fetch alert',
        isLoading: false
      });
      return null;
    }
  },
  
  // Clear selected alert
  clearSelectedAlert: () => {
    set({ selectedAlert: null });
  }
}));