import { apiClient } from "../../../shared/api/apiClient";
import type { RequestType, WorkRequest } from "../../../shared/types/domain";

export type WorkRequestPayload = {
  requestType: RequestType;
  title: string;
  content: string;
  amount?: string | null;
};

export function listRequests() {
  return apiClient<WorkRequest[]>("/requests");
}

export function getRequest(requestId: string) {
  return apiClient<WorkRequest>(`/requests/${requestId}`);
}

export function createRequest(payload: WorkRequestPayload) {
  return apiClient<WorkRequest>("/requests", { method: "POST", body: payload });
}

export function updateRequest(requestId: string, payload: Partial<WorkRequestPayload>) {
  return apiClient<WorkRequest>(`/requests/${requestId}`, { method: "PATCH", body: payload });
}

export function submitRequest(requestId: string) {
  return apiClient<WorkRequest>(`/requests/${requestId}/submit`, { method: "POST" });
}

export function cancelRequest(requestId: string) {
  return apiClient<WorkRequest>(`/requests/${requestId}/cancel`, { method: "POST" });
}
