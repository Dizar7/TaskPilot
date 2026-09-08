import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { askAi, createRequestDraft } from "../features/ai-assistant/api";
import { getRequest } from "../features/requests/api";
import {
  getRequestStatusLabel,
  getRequestTypeLabel,
} from "../features/requests/constants";
import { Button } from "../shared/components/Button";
import { ApiError } from "../shared/api/apiClient";
import type { AiAskResponse } from "../shared/types/domain";

// 문서 검색 답변과 AI 업무 요청서 초안 생성 화면
type AiAssistantPageProps = {
  onDraftCreated: (requestId: string) => void;
};

export function AiAssistantPage({ onDraftCreated }: AiAssistantPageProps) {
  const queryClient = useQueryClient();
  const [message, setMessage] = useState("");
  const [answer, setAnswer] = useState<AiAskResponse | null>(null);
  const [draftId, setDraftId] = useState<string | null>(null);
  const draftQuery = useQuery({
    queryKey: ["requests", draftId],
    queryFn: () => getRequest(draftId ?? ""),
    enabled: Boolean(draftId),
  });
  const draft = draftQuery.data;
  const askMutation = useMutation({
    mutationFn: askAi,
    onMutate: () => {
      // 문서 검색과 초안 생성 결과가 동시에 보여 혼동되지 않도록 반대쪽 상태를 비운다.
      setAnswer(null);
      draftMutation.reset();
    },
    onSuccess: setAnswer,
  });
  const draftMutation = useMutation({
    mutationFn: createRequestDraft,
    onMutate: () => {
      setDraftId(null);
      askMutation.reset();
    },
    onSuccess: (request) => {
      // 생성된 초안을 업무 요청 캐시에 연결해 별도 새로고침 없이 상세 화면에서 확인
      queryClient.setQueryData(["requests", request.id], request);
      setDraftId(request.id);
      onDraftCreated(request.id);
      void queryClient.invalidateQueries({ queryKey: ["requests"] });
    },
  });
  const isPending = askMutation.isPending || draftMutation.isPending;
  const messageText = message.trim();
  const error = askMutation.error ?? draftMutation.error;

  return (
    <section className="h-fit rounded-lg border border-zinc-200 bg-white p-5 shadow-[0_8px_24px_rgba(24,24,27,0.04)] sm:p-6 xl:min-h-[400px]">
      <h2 className="text-lg font-semibold text-zinc-950 xl:mt-2">AI 어시스턴트</h2>
      <textarea
        aria-label="AI 요청 내용"
        disabled={isPending}
        className="mt-4 min-h-28 w-full rounded-md border border-zinc-300 p-3 text-sm outline-none focus:border-emerald-700 xl:mt-10 xl:min-h-48"
        onChange={(event) => setMessage(event.target.value)}
        placeholder={"문서 질문 또는 업무 요청을 입력하세요.\n예: 신규 입사자 장비로 사용할 모니터 10대를 대당 30만 원에 구매하려고 합니다."}
        value={message}
      />
      <div className="mt-3 flex flex-wrap gap-2 xl:mt-4">
        <Button disabled={!messageText || isPending} onClick={() => askMutation.mutate(messageText)}>
          {askMutation.isPending ? "문서 검색 중..." : "문서 내용 검색"}
        </Button>
        <Button
          className="bg-emerald-700"
          disabled={!messageText || isPending}
          onClick={() => draftMutation.mutate(messageText)}
        >
          {draftMutation.isPending ? "AI 초안 작성 중..." : "AI 초안 요청"}
        </Button>
      </div>
      {isPending && (
        <p className="mt-3 text-sm text-zinc-600" role="status">
          {draftMutation.isPending ? "AI가 요청 초안을 작성하고 있습니다." : "문서에서 관련 내용을 찾아 답변을 작성하고 있습니다."}
        </p>
      )}
      {error && (
        <p className="mt-3 text-sm text-red-600" role="alert">
          {error instanceof ApiError ? error.message : "AI 요청 처리에 실패했습니다. 잠시 후 다시 시도해주세요."}
        </p>
      )}
      {draftQuery.isError && (
        <p className="mt-3 text-sm text-red-600" role="alert">요청의 최신 상태를 확인하지 못했습니다. 새로고침해주세요.</p>
      )}
      {answer && (
        <div className="mt-4 rounded-md bg-zinc-50 p-4 text-sm">
          <h3 className="font-semibold text-zinc-950">답변</h3>
          <p className="mt-2 whitespace-pre-wrap break-words text-zinc-700">{answer.answer}</p>
          <div className="mt-3 grid gap-2">
            {answer.references.map((reference) => (
              <div className="rounded border border-zinc-200 bg-white p-2" key={reference.chunkId}>
                <p className="font-medium text-zinc-900">{reference.documentTitle}</p>
                <p className="text-xs text-zinc-500">문서 조각 #{reference.chunkIndex}</p>
                <p className="mt-1 text-xs text-zinc-600">{reference.contentPreview}</p>
              </div>
            ))}
          </div>
        </div>
      )}
      {draft && (
        <div className="mt-4 rounded-md border border-emerald-200 bg-emerald-50 p-4 text-sm">
          <h3 className="font-semibold text-emerald-950">AI 작성 결과</h3>
          <p className="mt-2 break-words font-medium">{draft.title}</p>
          <p className="mt-2 whitespace-pre-wrap break-words text-emerald-900">{draft.content}</p>
          <p className="mt-2 text-xs text-emerald-700">
            {getRequestTypeLabel(draft.requestType)} · {getRequestStatusLabel(draft.status)} · 금액{" "}
            {draft.amount == null ? "해당 없음 또는 미정" : `${Number(draft.amount).toLocaleString("ko-KR")}원`}
          </p>
        </div>
      )}
    </section>
  );
}
