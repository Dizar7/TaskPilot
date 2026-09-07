import { apiClient } from "../../../shared/api/apiClient";
import type { AiAskResponse, WorkRequest } from "../../../shared/types/domain";

export function askAi(question: string) {
  return apiClient<AiAskResponse>("/ai/ask", { method: "POST", body: { question } });
}

export function createRequestDraft(message: string) {
  return apiClient<WorkRequest>("/ai/request-draft", { method: "POST", body: { message } });
}
