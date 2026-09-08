import type { Role } from "../types/domain";

export const USER_ROLES = ["EMPLOYEE", "APPROVER", "ADMIN"] as const;
export const REQUEST_TYPES = ["PURCHASE", "VACATION", "EQUIPMENT", "GENERAL"] as const;
export const REQUEST_STATUSES = ["DRAFT", "PENDING", "APPROVED", "REJECTED", "CANCELLED"] as const;

const USER_ROLE_LABELS: Record<Role, string> = {
  EMPLOYEE: "일반 사용자",
  APPROVER: "승인 담당자",
  ADMIN: "관리자",
};

export function getUserRoleLabel(role: Role) {
  return USER_ROLE_LABELS[role];
}
