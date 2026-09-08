import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { FormEvent, useState } from "react";
import {
  cancelRequest,
  getRequest,
  submitRequest,
  updateRequest,
} from "../features/requests/api";
import {
  approveRequest,
  listPendingApprovals,
  rejectRequest,
} from "../features/approvals/api";
import {
  getRequestStatusBadgeClass,
  getRequestStatusLabel,
  getRequestTypeLabel,
} from "../features/requests/constants";
import { ApiError } from "../shared/api/apiClient";
import { Button } from "../shared/components/Button";
import { Input } from "../shared/components/Input";
import { Modal } from "../shared/components/Modal";
import type { AuthUser, WorkRequest } from "../shared/types/domain";

// 업무 요청 상세 확인과 제출·취소·승인·반려 화면
type RequestDetailPageProps = {
  currentUser?: AuthUser;
  onSelectRequest: (requestId: string) => void;
  requestId: string | null;
};

export function RequestDetailPage({ currentUser, onSelectRequest, requestId }: RequestDetailPageProps) {
  const queryClient = useQueryClient();
  const canApprove = currentUser?.role === "ADMIN" || currentUser?.role === "APPROVER";
  const [comment, setComment] = useState("");
  const [editTitle, setEditTitle] = useState("");
  const [actionError, setActionError] = useState<string | null>(null);
  const [isDetailOpen, setIsDetailOpen] = useState(Boolean(requestId));
  const requestQuery = useQuery({
    queryKey: ["requests", requestId],
    queryFn: () => getRequest(requestId ?? ""),
    enabled: Boolean(requestId),
  });
  const pendingQuery = useQuery({
    queryKey: ["approvals", "pending"],
    queryFn: listPendingApprovals,
    enabled: canApprove,
  });

  // 상태 변경 결과를 상세 화면에 즉시 반영하고 연관 목록은 서버 값으로 다시 동기화
  const invalidate = (updatedRequest: WorkRequest) => {
    queryClient.setQueryData(["requests", updatedRequest.id], updatedRequest);
    void queryClient.invalidateQueries({ queryKey: ["requests"] });
    void queryClient.invalidateQueries({ queryKey: ["approvals"] });
    void queryClient.invalidateQueries({ queryKey: ["audit-logs"] });
  };
  const actionOptions = {
    onMutate: () => setActionError(null),
    onSuccess: invalidate,
    onError: (error: Error) => setActionError(
      error instanceof ApiError ? error.message : "요청 처리에 실패했습니다.",
    ),
  };
  const submitMutation = useMutation({ mutationFn: submitRequest, ...actionOptions });
  const cancelMutation = useMutation({ mutationFn: cancelRequest, ...actionOptions });
  const approveMutation = useMutation({ mutationFn: approveRequest, ...actionOptions });
  const rejectMutation = useMutation({
    mutationFn: ({ id, reason }: { id: string; reason: string }) => rejectRequest(id, reason),
    ...actionOptions,
  });
  const updateMutation = useMutation({
    mutationFn: ({ id, title }: { id: string; title: string }) => updateRequest(id, { title }),
    ...actionOptions,
  });

  function handleUpdate(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (requestId && editTitle) {
      updateMutation.mutate({ id: requestId, title: editTitle });
    }
  }

  const request = requestQuery.data;
  // 버튼 노출은 사용성을 위한 1차 제어이며 최종 소유권·역할 검사는 백엔드 담당
  const isOwner = Boolean(currentUser && request?.requesterId === currentUser.id);
  const amountLabel = request?.amount == null
    ? "-"
    : `${Number(request.amount).toLocaleString("ko-KR")}원`;

  return (
    <>
      <section className="rounded-lg border border-zinc-200 bg-white p-5 shadow-[0_8px_24px_rgba(24,24,27,0.04)] sm:p-6">
        <div className="flex items-center justify-between gap-3">
          <h2 className="text-lg font-semibold text-zinc-950">요청 상세</h2>
          {canApprove && (
            <button
              className="text-sm font-medium text-emerald-700 hover:text-emerald-900"
              onClick={() => setIsDetailOpen(true)}
              type="button"
            >
              승인 대기 {pendingQuery.data ? `${pendingQuery.data.length}건` : "목록"}
            </button>
          )}
        </div>
        {!requestId && (
          <p className="mt-3 text-sm text-zinc-500">
            요청 목록에서 항목을 선택하면 상세 내용을 확인할 수 있습니다.
          </p>
        )}
        {requestId && requestQuery.isLoading && (
          <p className="mt-3 text-sm text-zinc-500">요청 상세를 불러오는 중입니다.</p>
        )}
        {requestQuery.isError && (
          <p className="mt-3 text-sm text-red-600">요청 상세 조회 실패</p>
        )}
        {request && (
          <button
            className="mt-4 flex min-h-20 w-full items-center justify-between gap-4 rounded-md border border-zinc-200 bg-zinc-50 p-4 text-left transition-colors hover:border-emerald-700 hover:bg-emerald-50/40"
            onClick={() => setIsDetailOpen(true)}
            type="button"
          >
            <span className="min-w-0">
              <span className="block truncate text-sm font-semibold text-zinc-950">
                {request.title}
              </span>
              <span className="mt-1 flex items-center gap-2 text-xs text-zinc-500">
                <span>{getRequestTypeLabel(request.requestType)} · 금액 {amountLabel}</span>
                {request.aiGenerated && (
                  <span className="rounded bg-sky-50 px-1.5 py-0.5 font-medium text-sky-700 ring-1 ring-inset ring-sky-200">
                    AI 생성
                  </span>
                )}
              </span>
            </span>
            <span className="flex shrink-0 items-center gap-3">
              <span className={`rounded px-2 py-1 text-xs ring-1 ring-inset ${getRequestStatusBadgeClass(request.status)}`}>
                {getRequestStatusLabel(request.status)}
              </span>
              <span className="text-sm font-medium text-emerald-700">상세 보기</span>
            </span>
          </button>
        )}
      </section>

      <Modal onClose={() => setIsDetailOpen(false)} open={isDetailOpen} title="요청 상세">
        {!requestId && (
          <p className="rounded-md bg-zinc-50 p-4 text-sm text-zinc-600">
            요청 목록에서 항목을 선택하세요.
          </p>
        )}
        {requestId && requestQuery.isLoading && (
          <p className="text-sm text-zinc-500">요청을 불러오는 중입니다.</p>
        )}
        {requestQuery.isError && <p className="text-sm text-red-600">요청 상세 조회 실패</p>}
        {actionError && (
          <p className="mb-4 text-sm text-red-600" role="alert">{actionError}</p>
        )}
        {request && (
          <div className="grid gap-4">
            <div className="rounded-md bg-zinc-50 p-4 text-sm">
              <div className="flex items-center justify-between gap-3">
                <h3 className="font-semibold text-zinc-950">{request.title}</h3>
                <span className={`shrink-0 rounded px-2 py-1 text-xs ring-1 ring-inset ${getRequestStatusBadgeClass(request.status)}`}>
                  {getRequestStatusLabel(request.status)}
                </span>
              </div>
              <p className="mt-3 whitespace-pre-wrap break-words text-zinc-700">{request.content}</p>
              <div className="mt-3 flex items-center gap-2 text-xs text-zinc-500">
                <span>{getRequestTypeLabel(request.requestType)} · 금액 {amountLabel}</span>
                {request.aiGenerated && (
                  <span className="rounded bg-sky-50 px-1.5 py-0.5 font-medium text-sky-700 ring-1 ring-inset ring-sky-200">
                    AI 생성
                  </span>
                )}
              </div>
            </div>
            {isOwner && request.status === "DRAFT" && (
              <form className="flex gap-2" onSubmit={handleUpdate}>
                <Input
                  className="min-w-0 flex-1"
                  onChange={(event) => setEditTitle(event.target.value)}
                  placeholder="초안 제목 수정"
                  value={editTitle}
                />
                <Button disabled={!editTitle || updateMutation.isPending} type="submit">수정</Button>
              </form>
            )}
            <div className="flex flex-wrap gap-2">
              {isOwner && (
                <>
                  <Button
                    disabled={request.status !== "DRAFT" || submitMutation.isPending}
                    onClick={() => submitMutation.mutate(request.id)}
                  >
                    제출
                  </Button>
                  <Button
                    className="bg-zinc-700"
                    disabled={!['DRAFT', 'PENDING'].includes(request.status) || cancelMutation.isPending}
                    onClick={() => cancelMutation.mutate(request.id)}
                  >
                    취소
                  </Button>
                </>
              )}
              {canApprove && (
                <Button
                  className="bg-emerald-700"
                  disabled={request.status !== "PENDING" || approveMutation.isPending}
                  onClick={() => approveMutation.mutate(request.id)}
                >
                  승인
                </Button>
              )}
            </div>
            {canApprove && (
              <div className="grid gap-2">
                <Input
                  onChange={(event) => setComment(event.target.value)}
                  placeholder="반려 사유"
                  value={comment}
                />
                <Button
                  className="bg-red-700"
                  disabled={request.status !== "PENDING" || !comment || rejectMutation.isPending}
                  onClick={() => rejectMutation.mutate({ id: request.id, reason: comment })}
                >
                  반려
                </Button>
              </div>
            )}
          </div>
        )}

        {canApprove && (
          <div className="mt-6 border-t border-zinc-200 pt-5">
            <h3 className="text-sm font-semibold text-zinc-900">승인 대기 목록</h3>
            <div className="mt-3 grid gap-2 text-sm">
              {pendingQuery.isError && (
                <p className="text-red-600">승인 대기 조회 실패 또는 권한 없음</p>
              )}
              {!pendingQuery.isLoading && !pendingQuery.isError && (pendingQuery.data ?? []).length === 0 && (
                <p className="text-zinc-500">승인 대기 중인 요청이 없습니다.</p>
              )}
              {(pendingQuery.data ?? []).map((item) => (
                <button
                  className="rounded-md border border-zinc-200 p-3 text-left hover:border-emerald-700"
                  key={item.id}
                  onClick={() => onSelectRequest(item.id)}
                  type="button"
                >
                  {item.title} · {getRequestTypeLabel(item.requestType)}
                </button>
              ))}
            </div>
          </div>
        )}
      </Modal>
    </>
  );
}
