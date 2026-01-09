import axios from "axios";

const baseURL = import.meta.env.VITE_API_URL || "http://localhost:8000";

export const api = {
  analyze: (youtube_url) =>
    axios.post(`${baseURL}/analyze`, {
      youtube_url,
      force_refresh: false,
    }),
  health: () => axios.get(`${baseURL}/health`),
};
