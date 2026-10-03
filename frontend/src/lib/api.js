import axios from "axios";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
export const API = `${BACKEND_URL}/api`;

const TOKEN_KEY = "leadders_token";
export const getToken = () => localStorage.getItem(TOKEN_KEY);
export const setToken = (t) => localStorage.setItem(TOKEN_KEY, t);
export const clearToken = () => localStorage.removeItem(TOKEN_KEY);

const client = axios.create({ baseURL: API, withCredentials: true });
client.interceptors.request.use((config) => {
  const t = getToken();
  if (t) config.headers.Authorization = `Bearer ${t}`;
  return config;
});

// Auth
export const login = (email, password) =>
  client.post("/auth/login", { email, password }).then((r) => r.data);
export const fetchMe = () => client.get("/auth/me").then((r) => r.data);
export const googleSession = (session_id) =>
  client.post("/auth/google/session", { session_id }).then((r) => r.data);
export const logoutApi = () => client.post("/auth/logout").then((r) => r.data);

// Utenti CRM (admin)
export const listUsers = () => client.get("/users").then((r) => r.data);
export const createUser = (payload) => client.post("/users", payload).then((r) => r.data);
export const deleteUser = (email) => client.delete(`/users/${encodeURIComponent(email)}`).then((r) => r.data);

// Impostazioni sito & chatbot
export const getPublicSettings = () => client.get("/settings/public").then((r) => r.data);
export const getSettings = () => client.get("/settings").then((r) => r.data);
export const saveSettings = (payload) => client.put("/settings", payload).then((r) => r.data);

// Chat agente AI (pubblico)
export const startChat = () => client.post("/chat/start").then((r) => r.data);
export const sendChatMessage = (session_id, text) =>
  client.post("/chat/message", { session_id, text }).then((r) => r.data);

// Lead CRM (protetto)
export const listLeads = (params) => client.get("/leads", { params }).then((r) => r.data);
export const getLead = (id) => client.get(`/leads/${id}`).then((r) => r.data);
export const updateStage = (id, pipeline_stage) =>
  client.patch(`/leads/${id}/stage`, { pipeline_stage }).then((r) => r.data);
export const updateNote = (id, note_consulente) =>
  client.patch(`/leads/${id}/note`, { note_consulente }).then((r) => r.data);
export const deleteLead = (id) => client.delete(`/leads/${id}`).then((r) => r.data);
export const getStats = () => client.get("/stats").then((r) => r.data);
export const getPipeline = () => client.get("/pipeline").then((r) => r.data);

// GDPR
export const listConsents = () => client.get("/consents").then((r) => r.data);
export const exportConsents = () =>
  client.get("/consents/export", { responseType: "blob" }).then((r) => r.data);
