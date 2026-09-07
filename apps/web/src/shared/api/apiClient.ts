// 백엔드 API 요청, JWT 인증 헤더와 공통 오류 처리
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000/api";
const TOKEN_STORAGE_KEY = "taskpilot.accessToken";

export class ApiError extends Error {
  constructor(
    message: string,
    public readonly status: number,
  ) {
    super(message);
  }
}

type ApiRequestOptions = Omit<RequestInit, "body"> & {
  body?: unknown;
  auth?: boolean;
};

export function getAccessToken(): string | null {
  return localStorage.getItem(TOKEN_STORAGE_KEY);
}

export function setAccessToken(token: string): void {
  // 포트폴리오 범위에서는 localStorage를 사용하며, 운영 배포 전에는 HttpOnly 쿠키 전환 필요
  localStorage.setItem(TOKEN_STORAGE_KEY, token);
}

export function clearAccessToken(): void {
  localStorage.removeItem(TOKEN_STORAGE_KEY);
}

export async function apiClient<T>(path: string, options: ApiRequestOptions = {}): Promise<T> {
  // JSON과 파일 업로드가 같은 API 진입점을 사용하도록 헤더와 본문 직렬화를 공통 처리
  const headers = new Headers(options.headers);
  const isFormData = options.body instanceof FormData;
  if (!isFormData && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  if (options.auth !== false) {
    const token = getAccessToken();
    if (token) {
      headers.set("Authorization", `Bearer ${token}`);
    }
  }

  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers,
    body: isFormData ? (options.body as FormData) : options.body ? JSON.stringify(options.body) : undefined,
  });

  if (!response.ok) {
    const detail = await readErrorDetail(response);
    if (response.status === 401) {
      // 만료되거나 유효하지 않은 토큰은 즉시 제거해 로그인 화면으로 돌아가게 한다.
      clearAccessToken();
      window.dispatchEvent(new Event("taskpilot:auth-changed"));
    }
    throw new ApiError(detail ?? `API request failed: ${response.status}`, response.status);
  }

  if (response.status === 204) {
    return undefined as T;
  }
  return response.json() as Promise<T>;
}

async function readErrorDetail(response: Response): Promise<string | null> {
  try {
    const payload = (await response.json()) as { detail?: unknown };
    if (typeof payload.detail === "string") {
      return payload.detail;
    }
  } catch {
    return null;
  }
  return null;
}
