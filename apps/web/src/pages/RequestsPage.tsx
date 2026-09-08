import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { FormEvent, useState } from "react";
import { createRequest, listRequests } from "../features/requests/api";
import {
  getRequestStatusBadgeClass,
  getRequestStatusLabel,
  getRequestTypeLabel,
} from "../features/requests/constants";
import { Button } from "../shared/components/Button";
import { Input } from "../shared/components/Input";
import { Modal } from "../shared/components/Modal";
import type { RequestType, WorkRequest } from "../shared/types/domain";

// 업무 요청 작성과 최근 요청 목록 화면
type RequestsPageProps = {
  onSelectRequest: (requestId: string) => void;
};

const REQUEST_TYPES: RequestType[] = ["PURCHASE", "VACATION", "EQUIPMENT", "GENERAL"];

const emptyForm = {
  requestType: "GENERAL" as RequestType,
  title: "",
  content: "",
  amount: "",
};

export function RequestsPage({ onSelectRequest }: RequestsPageProps) {
  const queryClient = useQueryClient();
  const [form, setForm] = useState(emptyForm);
  const [isAllRequestsOpen, setIsAllRequestsOpen] = useState(false);
  const requestsQuery = useQuery({ queryKey: ["requests"], queryFn: listRequests });
  const createMutation = useMutation({
    mutationFn: createRequest,
    onSuccess: (request) => {
      setForm(emptyForm);
      onSelectRequest(request.id);
      void queryClient.invalidateQueries({ queryKey: ["requests"] });
    },
  });

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    createMutation.mutate({
      requestType: form.requestType,
      title: form.title,
      content: form.content,
      amount: form.amount || null,
    });
  }

  const requests = requestsQuery.data ?? [];
  // 기본 화면은 최근 3건만 유지하고 전체 목록은 모달에서 확인
  const recentRequests = requests.slice(0, 3);

  function selectRequest(requestId: string) {
    setIsAllRequestsOpen(false);
    onSelectRequest(requestId);
  }

  return (
    <section className="rounded-lg border border-zinc-200 bg-white p-5 shadow-[0_8px_24px_rgba(24,24,27,0.04)] sm:p-6">
      <h2 className="text-lg font-semibold text-zinc-950">업무 요청</h2>

      <form className="mt-5 grid gap-4" onSubmit={handleSubmit}>
        <label className="grid gap-2 text-sm font-medium text-zinc-700" htmlFor="request-type">
          요청 유형
          <select
            className="h-11 rounded-md border border-zinc-300 bg-white px-3 text-sm outline-none focus:border-emerald-700 focus:ring-2 focus:ring-emerald-700/10"
            id="request-type"
            onChange={(event) => setForm({ ...form, requestType: event.target.value as RequestType })}
            value={form.requestType}
          >
            {REQUEST_TYPES.map((type) => (
              <option key={type} value={type}>
                {getRequestTypeLabel(type)}
              </option>
            ))}
          </select>
        </label>
        <label className="grid gap-2 text-sm font-medium text-zinc-700" htmlFor="request-title">
          요청 제목
          <Input
            className="h-11 w-full border-zinc-300 focus:border-emerald-700 focus:ring-2 focus:ring-emerald-700/10"
            id="request-title"
            onChange={(event) => setForm({ ...form, title: event.target.value })}
            placeholder="요청 제목 입력"
            value={form.title}
          />
        </label>
        <label className="grid gap-2 text-sm font-medium text-zinc-700" htmlFor="request-content">
          요청 내용
          <textarea
            className="min-h-24 rounded-md border border-zinc-300 bg-white px-3 py-2 text-sm outline-none focus:border-emerald-700 focus:ring-2 focus:ring-emerald-700/10"
            id="request-content"
            onChange={(event) => setForm({ ...form, content: event.target.value })}
            placeholder="요청할 내용을 입력하세요."
            value={form.content}
          />
        </label>
        <label className="grid gap-2 text-sm font-medium text-zinc-700" htmlFor="request-amount">
          금액 (선택)
          <Input
            className="h-11 w-full border-zinc-300 focus:border-emerald-700 focus:ring-2 focus:ring-emerald-700/10"
            id="request-amount"
            onChange={(event) => setForm({ ...form, amount: event.target.value })}
            placeholder="금액 입력"
            type="number"
            value={form.amount}
          />
        </label>
        {createMutation.isError && (
          <p className="text-sm text-red-600">요청 생성에 실패했습니다.</p>
        )}
        <Button
          className="h-11 w-full bg-emerald-700 hover:bg-emerald-800 disabled:bg-zinc-300"
          disabled={createMutation.isPending || !form.title || !form.content}
          type="submit"
        >
          요청 초안 생성
        </Button>
      </form>

      <div className="mt-7 flex items-center justify-between gap-3 border-t border-zinc-200 pt-5">
        <h3 className="text-sm font-semibold text-zinc-900">최근 요청</h3>
        <span className="text-xs text-zinc-500">전체 {requests.length}건</span>
      </div>
      <div className="mt-3 grid gap-2">
        {requestsQuery.isLoading && <p className="text-sm text-zinc-500">요청을 불러오는 중입니다.</p>}
        {requestsQuery.isError && <p className="text-sm text-red-600">요청 목록 조회 실패</p>}
        {!requestsQuery.isLoading && !requestsQuery.isError && recentRequests.length === 0 && (
          <p className="rounded-md bg-zinc-50 p-4 text-sm text-zinc-500">등록된 요청이 없습니다.</p>
        )}
        {recentRequests.map((request) => (
          <RequestRow key={request.id} onSelectRequest={selectRequest} request={request} />
        ))}
      </div>
      {requests.length > 3 && (
        <button
          className="mt-3 w-full rounded-md border border-zinc-200 py-2.5 text-sm font-medium text-zinc-700 hover:border-zinc-400 hover:bg-zinc-50"
          onClick={() => setIsAllRequestsOpen(true)}
          type="button"
        >
          전체 {requests.length}건 보기
        </button>
      )}

      <Modal
        onClose={() => setIsAllRequestsOpen(false)}
        open={isAllRequestsOpen}
        title="전체 업무 요청"
      >
        <div className="grid gap-2">
          {requests.map((request) => (
            <RequestRow key={request.id} onSelectRequest={selectRequest} request={request} />
          ))}
        </div>
      </Modal>
    </section>
  );
}

function RequestRow({
  request,
  onSelectRequest,
}: {
  request: WorkRequest;
  onSelectRequest: (requestId: string) => void;
}) {
  // 최근 목록과 전체 목록이 동일한 행 표현과 선택 동작을 공유
  return (
    <button
      className="min-h-16 w-full rounded-md border border-zinc-200 bg-zinc-50 p-3 text-left text-sm transition-colors hover:border-emerald-700 hover:bg-emerald-50/40"
      onClick={() => onSelectRequest(request.id)}
      type="button"
    >
      <div className="flex items-center justify-between gap-3">
        <span className="min-w-0 truncate font-medium text-zinc-950">{request.title}</span>
        <span className={`shrink-0 rounded px-2 py-1 text-xs ring-1 ring-inset ${getRequestStatusBadgeClass(request.status)}`}>
          {getRequestStatusLabel(request.status)}
        </span>
      </div>
      <div className="mt-1 flex items-center gap-2 text-xs text-zinc-500">
        <span>{getRequestTypeLabel(request.requestType)}</span>
        {request.aiGenerated && (
          <span className="rounded bg-sky-50 px-1.5 py-0.5 font-medium text-sky-700 ring-1 ring-inset ring-sky-200">
            AI 생성
          </span>
        )}
      </div>
    </button>
  );
}
