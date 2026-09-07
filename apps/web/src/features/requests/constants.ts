import type { RequestStatus, RequestType } from "../../shared/types/domain";

const REQUEST_TYPE_LABELS: Record<RequestType, string> = {
  PURCHASE: "구매 요청",
  VACATION: "휴가 신청",
  EQUIPMENT: "장비 요청",
  GENERAL: "일반 요청",
};

const REQUEST_STATUS_LABELS: Record<RequestStatus, string> = {
  DRAFT: "초안(미제출)",
  PENDING: "승인 대기",
  APPROVED: "승인 완료",
  REJECTED: "반려",
  CANCELLED: "취소",
};

const REQUEST_STATUS_BADGE_CLASSES: Record<RequestStatus, string> = {
  DRAFT: "bg-zinc-100 text-zinc-600 ring-zinc-200",
  PENDING: "bg-amber-50 text-amber-700 ring-amber-200",
  APPROVED: "bg-emerald-50 text-emerald-700 ring-emerald-200",
  REJECTED: "bg-red-50 text-red-700 ring-red-200",
  CANCELLED: "bg-zinc-100 text-zinc-500 ring-zinc-200",
};

export const REQUEST_QUERY_KEYS = {
  list: ["requests"],
} as const;

export function getRequestTypeLabel(type: RequestType) {
  return REQUEST_TYPE_LABELS[type];
}

export function getRequestStatusLabel(status: RequestStatus) {
  return REQUEST_STATUS_LABELS[status];
}

export function getRequestStatusBadgeClass(status: RequestStatus) {
  return REQUEST_STATUS_BADGE_CLASSES[status];
}
