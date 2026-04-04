import type {
  LoginRequest,
  RegisterRequest,
  RegisterResponse,
  UserSession,
} from "@/shared/api/contracts";
import { request } from "@/shared/api/http";

export function register(payload: RegisterRequest) {
  return request<RegisterResponse>("/api/user/web/register", {
    body: JSON.stringify(payload),
    headers: {
      "Content-Type": "application/json",
    },
    method: "POST",
  });
}

export function login(payload: LoginRequest) {
  return request<UserSession>("/api/user/web/login", {
    body: JSON.stringify(payload),
    headers: {
      "Content-Type": "application/json",
    },
    method: "POST",
  });
}

export function getCurrentUser() {
  return request<UserSession>("/api/user/web/me");
}

export function logout() {
  return request<void>("/api/user/web/logout", {
    method: "POST",
  });
}
