// API Server for User Authentication and Profile Management
const express = require('express');
const cors = require('cors');
const path = require('path');
require('dotenv').config();

// Import authentication routes
const authRoutes = require('./auth');

const app = express();
const PORT = process.env.PORT || 3000;

// Middleware
app.use(cors({
  origin: '*', // Allow all for dev/mobile testing
  methods: ['GET', 'POST', 'PUT', 'DELETE', 'OPTIONS'],
  allowedHeaders: ['Content-Type', 'Authorization', 'X-Requested-With']
}));

// Simple request logging for debugging mobile connections
app.use((req, res, next) => {
  console.log(`[${new Date().toISOString()}] ${req.method} ${req.url} - ${req.ip}`);
  next();
});

app.use(express.json());
app.use(express.urlencoded({ extended: true }));

// Serve static files (for frontend if needed)
app.use(express.static(path.join(__dirname, 'public')));

// API Routes
app.use('/api/auth', authRoutes);
app.get('/api/search', require('./search').handleUserSearch);

// Location Persistence Endpoint
const db = require('./database');
app.post('/api/location', async (req, res) => {
  const { userId, latitude, longitude } = req.body;
  if (!userId || !latitude || !longitude) return res.status(400).json({ error: 'Missing data' });

  try {
    await db.run('UPDATE users SET latitude = ?, longitude = ? WHERE id = ?', [latitude, longitude, userId]);
    res.json({ success: true });
  } catch (e) {
    console.error('Location save failed:', e);
    res.status(500).json({ error: 'Failed' });
  }
});

// Health check endpoint
app.get('/api/health', (req, res) => {
  res.json({ status: 'OK', timestamp: new Date().toISOString() });
});

// Catch-all route for frontend (if serving a SPA)
app.get('*', (req, res) => {
  res.sendFile(path.join(__dirname, 'public', 'index.html'));
});

// Error handling middleware
app.use((err, req, res, next) => {
  console.error(err.stack);
  res.status(500).json({ error: 'Something went wrong!' });
});

// Start server
app.listen(PORT, () => {
  console.log(`Server is running on port ${PORT}`);
  console.log(`Authentication API available at http://localhost:${PORT}/api/auth`);
  console.log(`Health check available at http://localhost:${PORT}/api/health`);

  // Start background pre-warming job (every 5 minutes)
  const { prewarmCache } = require('./jobs/prewarm');
  setTimeout(() => prewarmCache(), 10000); // Initial run after 10s
  setInterval(prewarmCache, 5 * 60 * 1000);
});

module.exports = app;