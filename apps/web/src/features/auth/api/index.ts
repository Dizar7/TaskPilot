import { apiClient } from "../../../shared/api/apiClient";
import type { AuthUser, LoginResponse } from "../../../shared/types/domain";

export type LoginPayload = {
  email: string;
  password: string;
};

export type RegisterPayload = LoginPayload & {
  name: string;
  dateOfBirth?: string | null;
};

export function login(payload: LoginPayload) {
  return apiClient<LoginResponse>("/auth/login", { method: "POST", body: payload, auth: false });
}

export function register(payload: RegisterPayload) {
  return apiClient<AuthUser>("/auth/register", { method: "POST", body: payload, auth: false });
}

export function getMe() {
  return apiClient<AuthUser>("/auth/me");
}
