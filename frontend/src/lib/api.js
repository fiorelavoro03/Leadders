import axios from "axios";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
export const API = `${BACKEND_URL}/api`;

const client = axios.create({ baseURL: API });

export const submitQuiz = (payload) => client.post("/leads", payload).then((r) => r.data);
export const listLeads = (params) => client.get("/leads", { params }).then((r) => r.data);
export const getLead = (id) => client.get(`/leads/${id}`).then((r) => r.data);
export const updateStage = (id, pipeline_stage) =>
  client.patch(`/leads/${id}/stage`, { pipeline_stage }).then((r) => r.data);
export const updateNote = (id, note_consulente) =>
  client.patch(`/leads/${id}/note`, { note_consulente }).then((r) => r.data);
export const deleteLead = (id) => client.delete(`/leads/${id}`).then((r) => r.data);
export const getStats = () => client.get("/stats").then((r) => r.data);
export const getPipeline = () => client.get("/pipeline").then((r) => r.data);
