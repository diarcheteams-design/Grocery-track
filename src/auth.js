const express = require('express');
const bcrypt = require('bcrypt');
const jwt = require('jsonwebtoken');
const db = require('./database');
const { v4: uuidv4 } = require('uuid');

const router = express.Router();

// Secret for JWT tokens (in production, use environment variables)
const JWT_SECRET = process.env.JWT_SECRET || 'your-super-secret-jwt-key-change-in-production';

// User registration endpoint
router.post('/register', async (req, res) => {
  try {
    const { username, email, password, firstName, lastName } = req.body;

    // Validate required fields
    if (!username || !email || !password) {
      return res.status(400).json({ error: 'Username, email, and password are required' });
    }

    // Check if user already exists
    db.get('SELECT id FROM users WHERE username = ? OR email = ?', [username, email], (err, row) => {
      if (err) {
        console.error('Database error during registration check:', err);
        return res.status(500).json({ error: 'Database error' });
      }

      if (row) {
        return res.status(409).json({ error: 'Username or email already exists' });
      }

      // Hash the password
      bcrypt.hash(password, 10, (err, hashedPassword) => {
        if (err) {
          console.error('Error hashing password:', err);
          return res.status(500).json({ error: 'Error processing registration' });
        }

        // Insert new user
        const query = `
          INSERT INTO users (username, email, password_hash, first_name, last_name)
          VALUES (?, ?, ?, ?, ?)
        `;
        
        db.run(query, [username, email, hashedPassword, firstName, lastName], function(err) {
          if (err) {
            console.error('Database error during user creation:', err);
            return res.status(500).json({ error: 'Database error' });
          }

          // Fetch the created user (without password hash)
          db.get('SELECT id, username, email, first_name, last_name, profile_picture_url, created_at FROM users WHERE id = ?', 
            [this.lastID], (err, user) => {
              if (err) {
                console.error('Error fetching created user:', err);
                return res.status(500).json({ error: 'Error creating user' });
              }

              res.status(201).json({ 
                message: 'User created successfully', 
                user: {
                  id: user.id,
                  username: user.username,
                  email: user.email,
                  firstName: user.first_name,
                  lastName: user.last_name,
                  profilePictureUrl: user.profile_picture_url,
                  createdAt: user.created_at
                }
              });
            });
        });
      });
    });
  } catch (error) {
    console.error('Registration error:', error);
    res.status(500).json({ error: 'Internal server error' });
  }
});

// User login endpoint
router.post('/login', (req, res) => {
  const { username, password } = req.body;

  if (!username || !password) {
    return res.status(400).json({ error: 'Username and password are required' });
  }

  // Find user by username or email
  const query = 'SELECT id, username, email, password_hash, first_name, last_name, profile_picture_url FROM users WHERE (username = ? OR email = ?) AND is_active = 1';
  
  db.get(query, [username, username], async (err, user) => {
    if (err) {
      console.error('Database error during login:', err);
      return res.status(500).json({ error: 'Database error' });
    }

    if (!user) {
      return res.status(401).json({ error: 'Invalid credentials' });
    }

    try {
      // Compare password
      const isMatch = await bcrypt.compare(password, user.password_hash);
      
      if (!isMatch) {
        return res.status(401).json({ error: 'Invalid credentials' });
      }

      // Generate JWT token
      const token = jwt.sign(
        { userId: user.id, username: user.username },
        JWT_SECRET,
        { expiresIn: '7d' } // Token expires in 7 days
      );

      // Return user info with token
      res.json({
        message: 'Login successful',
        token,
        user: {
          id: user.id,
          username: user.username,
          email: user.email,
          firstName: user.first_name,
          lastName: user.last_name,
          profilePictureUrl: user.profile_picture_url
        }
      });
    } catch (error) {
      console.error('Error comparing passwords:', error);
      res.status(500).json({ error: 'Internal server error' });
    }
  });
});

// Get user profile endpoint (requires authentication)
router.get('/profile', (req, res) => {
  const token = req.headers.authorization?.replace('Bearer ', '');
  
  if (!token) {
    return res.status(401).json({ error: 'Authentication token required' });
  }

  try {
    const decoded = jwt.verify(token, JWT_SECRET);
    
    const query = 'SELECT id, username, email, first_name, last_name, profile_picture_url, created_at FROM users WHERE id = ?';
    
    db.get(query, [decoded.userId], (err, user) => {
      if (err) {
        console.error('Database error fetching profile:', err);
        return res.status(500).json({ error: 'Database error' });
      }

      if (!user) {
        return res.status(404).json({ error: 'User not found' });
      }

      res.json({
        user: {
          id: user.id,
          username: user.username,
          email: user.email,
          firstName: user.first_name,
          lastName: user.last_name,
          profilePictureUrl: user.profile_picture_url,
          createdAt: user.created_at
        }
      });
    });
  } catch (error) {
    console.error('Token verification error:', error);
    res.status(401).json({ error: 'Invalid or expired token' });
  }
});

// Update user profile endpoint (requires authentication)
router.put('/profile', (req, res) => {
  const token = req.headers.authorization?.replace('Bearer ', '');
  
  if (!token) {
    return res.status(401).json({ error: 'Authentication token required' });
  }

  try {
    const decoded = jwt.verify(token, JWT_SECRET);
    const { firstName, lastName, profilePictureUrl } = req.body;

    // Update user profile
    const query = `
      UPDATE users 
      SET first_name = COALESCE(?, first_name), 
          last_name = COALESCE(?, last_name), 
          profile_picture_url = COALESCE(?, profile_picture_url),
          updated_at = CURRENT_TIMESTAMP
      WHERE id = ?
    `;

    db.run(query, [firstName, lastName, profilePictureUrl, decoded.userId], function(err) {
      if (err) {
        console.error('Database error updating profile:', err);
        return res.status(500).json({ error: 'Database error' });
      }

      if (this.changes === 0) {
        return res.status(404).json({ error: 'User not found' });
      }

      // Return updated user info
      const selectQuery = 'SELECT id, username, email, first_name, last_name, profile_picture_url, created_at FROM users WHERE id = ?';
      
      db.get(selectQuery, [decoded.userId], (err, user) => {
        if (err) {
          console.error('Database error fetching updated profile:', err);
          return res.status(500).json({ error: 'Database error' });
        }

        res.json({
          message: 'Profile updated successfully',
          user: {
            id: user.id,
            username: user.username,
            email: user.email,
            firstName: user.first_name,
            lastName: user.last_name,
            profilePictureUrl: user.profile_picture_url,
            createdAt: user.created_at
          }
        });
      });
    });
  } catch (error) {
    console.error('Token verification error:', error);
    res.status(401).json({ error: 'Invalid or expired token' });
  }
});

// Get user notifications endpoint (requires authentication)
router.get('/notifications', (req, res) => {
  const token = req.headers.authorization?.replace('Bearer ', '');
  
  if (!token) {
    return res.status(401).json({ error: 'Authentication token required' });
  }

  try {
    const decoded = jwt.verify(token, JWT_SECRET);
    
    const query = `
      SELECT id, title, message, type, is_read, created_at
      FROM notifications
      WHERE user_id = ?
      ORDER BY created_at DESC
      LIMIT 50
    `;
    
    db.all(query, [decoded.userId], (err, notifications) => {
      if (err) {
        console.error('Database error fetching notifications:', err);
        return res.status(500).json({ error: 'Database error' });
      }

      res.json({ notifications });
    });
  } catch (error) {
    console.error('Token verification error:', error);
    res.status(401).json({ error: 'Invalid or expired token' });
  }
});

// Mark notification as read endpoint (requires authentication)
router.put('/notifications/:id/read', (req, res) => {
  const token = req.headers.authorization?.replace('Bearer ', '');
  const notificationId = req.params.id;
  
  if (!token) {
    return res.status(401).json({ error: 'Authentication token required' });
  }

  try {
    const decoded = jwt.verify(token, JWT_SECRET);
    
    const query = 'UPDATE notifications SET is_read = 1 WHERE id = ? AND user_id = ?';
    
    db.run(query, [notificationId, decoded.userId], function(err) {
      if (err) {
        console.error('Database error updating notification:', err);
        return res.status(500).json({ error: 'Database error' });
      }

      if (this.changes === 0) {
        return res.status(404).json({ error: 'Notification not found or not authorized' });
      }

      res.json({ message: 'Notification marked as read' });
    });
  } catch (error) {
    console.error('Token verification error:', error);
    res.status(401).json({ error: 'Invalid or expired token' });
  }
});

// Create a new notification (admin or system function)
router.post('/notifications', (req, res) => {
  const token = req.headers.authorization?.replace('Bearer ', '');
  const { userId, title, message, type = 'info' } = req.body;
  
  if (!token) {
    return res.status(401).json({ error: 'Authentication token required' });
  }

  try {
    const decoded = jwt.verify(token, JWT_SECRET);
    
    // In a real app, you might want to verify admin privileges here
    
    const query = `
      INSERT INTO notifications (user_id, title, message, type)
      VALUES (?, ?, ?, ?)
    `;
    
    db.run(query, [userId, title, message, type], function(err) {
      if (err) {
        console.error('Database error creating notification:', err);
        return res.status(500).json({ error: 'Database error' });
      }

      res.status(201).json({ 
        message: 'Notification created successfully',
        notificationId: this.lastID 
      });
    });
  } catch (error) {
    console.error('Token verification error:', error);
    res.status(401).json({ error: 'Invalid or expired token' });
  }
});

module.exports = router;