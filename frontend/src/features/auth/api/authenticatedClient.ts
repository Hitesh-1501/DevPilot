import axios from "axios";
import { API_BASE_URL } from "../../../api/client";
import { useAuthStore } from "../store/authStore";

export const authenticatedClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    "Content-Type": "application/json",
  },
});

authenticatedClient.interceptors.request.use((config) => {
  const accessToken = useAuthStore.getState().accessToken;

  if (accessToken) {
    config.headers.Authorization = `Bearer ${accessToken}`;
  }

  return config;
});
