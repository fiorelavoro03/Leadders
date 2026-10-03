import axios from "axios";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
export const API = `${BACKEND_URL}/api`;

const client = axios.create({ baseURL: API });

// Chat agente AI
export const startChat = () => client.post("/chat/start").then((r) => r.data);
export const sendChatMessage = (session_id, text) =>
  client.post("/chat/message", { session_id, text }).then((r) => r.data);

// Lead CRM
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
export const exportConsentsUrl = () => `${API}/consents/export`;
