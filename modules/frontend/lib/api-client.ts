import axios from 'axios';
import type { AxiosInstance, AxiosError } from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:3030';

export interface ApiError {
  message: string;
  status?: number;
  details?: any;
}

export class ApiClient {
  private client: AxiosInstance;

  constructor() {
    this.client = axios.create({
      baseURL: API_BASE_URL,
      headers: {
        'Content-Type': 'application/json',
      },
    });

    // Add request interceptor to include auth token
    this.client.interceptors.request.use((config) => {
      const token = this.getToken();
      if (token) {
        config.headers.Authorization = `Bearer ${token}`;
      }
      return config;
    });

    // Add response interceptor for error handling
    this.client.interceptors.response.use(
      (response) => response,
      (error: AxiosError) => {
        if (error.response?.status === 401) {
          // Token expired or invalid
          this.clearToken();
          window.location.href = '/login';
        }
        return Promise.reject(this.handleError(error));
      }
    );
  }

  private handleError(error: AxiosError): ApiError {
    if (error.response) {
      return {
        message: (error.response.data as any)?.message || 'An error occurred',
        status: error.response.status,
        details: error.response.data,
      };
    } else if (error.request) {
      return {
        message: 'No response from server',
      };
    } else {
      return {
        message: error.message || 'An error occurred',
      };
    }
  }

  // Token management
  setToken(token: string) {
    localStorage.setItem('auth_token', token);
  }

  getToken(): string | null {
    return localStorage.getItem('auth_token');
  }

  clearToken() {
    localStorage.removeItem('auth_token');
  }

  isAuthenticated(): boolean {
    return !!this.getToken();
  }

  // Auth endpoints
  async login(email: string, password: string) {
    const response = await this.client.post('/auth/login', { email, password });
    if (response.data.token) {
      this.setToken(response.data.token);
    }
    return response.data;
  }

  async register(email: string, password: string, name: string) {
    const response = await this.client.post('/auth/register', { email, password, name });
    if (response.data.token) {
      this.setToken(response.data.token);
    }
    return response.data;
  }

  async logout() {
    try {
      await this.client.post('/auth/logout');
    } finally {
      this.clearToken();
    }
  }

  async getCurrentUser() {
    const response = await this.client.get('/auth/me');
    return response.data;
  }

  async forgotPassword(email: string) {
    const response = await this.client.post('/auth/forgot-password', { email });
    return response.data;
  }

  async updateUserSettings(settings: any) {
    const response = await this.client.put('/users/settings', settings);
    return response.data;
  }

  // Repository endpoints
  async getRepositories() {
    const response = await this.client.get('/repositories');
    return response.data;
  }

  async getRepository(id: string) {
    const response = await this.client.get(`/repositories/${id}`);
    return response.data;
  }

  async connectGitHub(code: string) {
    const response = await this.client.post('/integrations/github/connect', { code });
    return response.data;
  }

  async toggleRepositoryAI(repoId: string, enabled: boolean) {
    const response = await this.client.put(`/repositories/${repoId}/ai-review`, { enabled });
    return response.data;
  }

  // Review endpoints
  async getReviews(filters?: {
    repo?: string;
    status?: string;
    reviewer?: string;
    severity?: string;
  }) {
    const response = await this.client.get('/reviews', { params: filters });
    return response.data;
  }

  async getReview(id: string) {
    const response = await this.client.get(`/reviews/${id}`);
    return response.data;
  }

  async getAIResults(reviewId: string) {
    const response = await this.client.get(`/reviews/${reviewId}/ai-results`);
    return response.data;
  }

  async getReviewTimeline(reviewId: string) {
    const response = await this.client.get(`/reviews/${reviewId}/timeline`);
    return response.data;
  }

  // Comment endpoints
  async getComments(reviewId: string) {
    const response = await this.client.get(`/reviews/${reviewId}/comments`);
    return response.data;
  }

  async addComment(reviewId: string, content: string, fileId?: string, line?: number) {
    const response = await this.client.post(`/reviews/${reviewId}/comments`, {
      content,
      file_id: fileId,
      line,
    });
    return response.data;
  }

  async submitReviewDecision(reviewId: string, decision: 'approved' | 'changes_requested', comment?: string) {
    const response = await this.client.post(`/reviews/${reviewId}/decision`, {
      decision,
      comment,
    });
    return response.data;
  }
}

export const apiClient = new ApiClient();
