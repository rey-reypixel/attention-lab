import axios from 'axios';

/**
 * Base URL of the Python engine. Overridable at build time so the app can point
 * at something other than a local dev server, and so tests can assert against a
 * stable origin without depending on the developer's environment.
 */
export const API_BASE_URL: string =
  import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000';

export const apiClient = axios.create({
  baseURL: `${API_BASE_URL}/api/v1`,
});
