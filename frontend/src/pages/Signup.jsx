import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';

const Signup = () => {
  const navigate = useNavigate();
  const [formData, setFormData] = useState({ email: '', password: '' });
  const [loading, setLoading] = useState(false);

  const BACKEND_URL = 'http://localhost:8000/signup';

  const handleChange = (e) => {
    setFormData({ ...formData, [e.target.name]: e.target.value });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);

    try {
      const response = await fetch(BACKEND_URL, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(formData),
      });

      const data = await response.json();

      if (response.ok) {
        localStorage.setItem('isLoggedIn', 'true'); // ✅ Optional: auto-login after signup
        alert('Signup successful! Redirecting to Home...');
        navigate('/home'); // ✅ Redirect to Home
      } else {
        alert(data.detail || 'Signup failed.');
      }
    } catch (error) {
      console.error('❌ Error:', error);
      alert('Error connecting to backend: ' + error.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen relative bg-gradient-to-br from-gray-900 to-indigo-950 flex items-center justify-center text-white overflow-hidden">
      <div className="absolute top-20 left-10 w-72 h-72 bg-gradient-to-r from-purple-600/20 to-blue-500/20 rounded-full blur-3xl -z-1"></div>
      <div className="absolute bottom-1/3 right-10 w-64 h-64 bg-gradient-to-r from-blue-500/20 to-teal-500/20 rounded-full blur-3xl -z-1"></div>

      <motion.form
        onSubmit={handleSubmit}
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        className="relative z-10 bg-gray-800/30 backdrop-blur-lg border border-gray-700/50 rounded-2xl shadow-2xl p-10 w-96"
      >
        <h2 className="text-3xl font-bold text-center mb-6 text-blue-400">Sign Up</h2>

        <input
          type="email"
          name="email"
          placeholder="Email"
          required
          value={formData.email}
          onChange={handleChange}
          className="w-full mb-4 px-4 py-2 rounded-lg bg-gray-900/50 border border-gray-700 focus:outline-none focus:ring-2 focus:ring-blue-400"
        />

        <input
          type="password"
          name="password"
          placeholder="Password"
          required
          value={formData.password}
          onChange={handleChange}
          className="w-full mb-4 px-4 py-2 rounded-lg bg-gray-900/50 border border-gray-700 focus:outline-none focus:ring-2 focus:ring-purple-400"
        />

        <motion.button
          whileHover={{ scale: 1.05 }}
          whileTap={{ scale: 0.95 }}
          type="submit"
          disabled={loading}
          className="w-full bg-gradient-to-r from-purple-600 to-blue-500 hover:from-purple-700 hover:to-blue-600 py-2 rounded-lg text-white font-semibold transition-all"
        >
          {loading ? 'Creating account...' : 'Sign Up'}
        </motion.button>

        <p className="mt-4 text-center text-gray-400">
          Already have an account?{' '}
          <span onClick={() => navigate('/login')} className="text-blue-400 cursor-pointer">
            Log In
          </span>
        </p>
      </motion.form>
    </div>
  );
};

export default Signup;
