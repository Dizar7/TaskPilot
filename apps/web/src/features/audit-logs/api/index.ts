import { apiClient } from "../../../shared/api/apiClient";
import type { AuditLog } from "../../../shared/types/domain";

export function listAuditLogs() {
  return apiClient<AuditLog[]>("/audit-logs");
}
