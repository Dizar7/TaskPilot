import { apiClient } from "../../../shared/api/apiClient";
import type { WorkRequest } from "../../../shared/types/domain";

export function listPendingApprovals() {
  return apiClient<WorkRequest[]>("/approvals/pending");
}

export function approveRequest(requestId: string) {
  return apiClient<WorkRequest>(`/requests/${requestId}/approve`, { method: "POST", body: {} });
}

export function rejectRequest(requestId: string, comment: string) {
  return apiClient<WorkRequest>(`/requests/${requestId}/reject`, {
    method: "POST",
    body: { comment },
  });
}
