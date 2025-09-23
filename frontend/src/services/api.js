import axios from 'axios';

// Create axios instance with base configuration
const api = axios.create({
  baseURL: process.env.REACT_APP_API_URL + '/api',
  headers: {
    'Content-Type': 'application/json',
  },
});

// Add a request interceptor to include token
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('access_token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// Add a response interceptor to handle auth errors
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      // Token expired or invalid
      localStorage.removeItem('access_token');
      localStorage.removeItem('user');
      delete axios.defaults.headers.common['Authorization'];
      window.location.href = '/';
    }
    return Promise.reject(error);
  }
);

// Set default axios header when token exists
const setAuthToken = (token) => {
  if (token) {
    axios.defaults.headers.common['Authorization'] = `Bearer ${token}`;
  } else {
    delete axios.defaults.headers.common['Authorization'];
  }
};

// Initialize token on module load
const token = localStorage.getItem('access_token');
if (token) {
  setAuthToken(token);
}

// Auth API calls
export const authAPI = {
  register: (userData) => api.post('/auth/register', userData),
  login: (credentials) => api.post('/auth/login', credentials),
  getCurrentUser: () => api.get('/users/me'),
};

// Companion API calls
export const companionAPI = {
  getProfile: () => api.get('/companions/me'),
  getOnboardingQuestions: () => api.get('/onboarding/questions'),
  submitOnboarding: (answers) => api.post('/companions/onboard', answers),
  updateVibe: (vibeData) => api.patch('/companions/vibe', vibeData),
  getCompanions: (filters) => api.get('/companions', { params: filters }),
};

// Booking API calls
export const bookingAPI = {
  createBooking: (bookingData) => api.post('/bookings', bookingData),
  getBookings: (filters) => api.get('/bookings', { params: filters }),
  acceptBooking: (bookingId) => api.post(`/bookings/${bookingId}/accept`),
  updateBookingStatus: (bookingId, status) => api.patch(`/bookings/${bookingId}`, null, { params: { status } }),
};

export { setAuthToken };
export default api;