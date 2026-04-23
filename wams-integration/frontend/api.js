/**
 * src/api.js  —  updated to use Traefik as a single entry point.
 *
 * Before (direct ports):
 *   AUTH_URL    = http://localhost:8000
 *   GALLERY_URL = http://localhost:8001
 *
 * After (everything goes through Traefik on port 80):
 *   AUTH_URL    = http://localhost/api/auth
 *   GALLERY_URL = http://localhost/gallery
 *
 * Traefik reads the path prefix and routes to the right container.
 * No more hardcoded ports in the frontend!
 */

import axios from 'axios';

// Single base URL — Traefik handles routing to the right service
const BASE_URL = 'http://localhost';

export const authApi = axios.create({ baseURL: `${BASE_URL}` });
export const galleryApi = axios.create({ baseURL: `${BASE_URL}` });

// Attach JWT token to every Gallery API request
galleryApi.interceptors.request.use((config) => {
  const token = localStorage.getItem('token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// ── Auth API calls (routed by Traefik to auth_service:8000) ──────
export const login = (username, password) =>
  authApi.post('/api/auth/login/', { username, password });

export const register = (data) =>
  authApi.post('/api/auth/register/', data);

// ── Gallery API calls (routed by Traefik to gallery_service:8001) ─
export const getImages = (status) => {
  const params = status ? { status } : {};
  return galleryApi.get('/gallery/api/images/', { params });
};

export const getImageDetail = (id) =>
  galleryApi.get(`/gallery/api/images/${id}/`);

export const uploadImage = (formData) =>
  galleryApi.post('/gallery/api/images/', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });

export const verifyImage = (id) =>
  galleryApi.post(`/gallery/api/images/${id}/verify/`);

export const deleteImage = (id) =>
  galleryApi.delete(`/gallery/api/images/${id}/`);

export const getStats = () =>
  galleryApi.get('/gallery/api/stats/');

export const getHealth = () =>
  galleryApi.get('/gallery/api/health/');
