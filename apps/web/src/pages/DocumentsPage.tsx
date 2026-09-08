import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { FormEvent, useRef, useState } from "react";
import {
  createDocumentChunks,
  createDocumentEmbeddings,
  deleteDocument,
  listDocumentChunks,
  listDocuments,
  uploadDocument,
} from "../features/documents/api";
import { Button } from "../shared/components/Button";
import { Input } from "../shared/components/Input";
import { ApiError } from "../shared/api/apiClient";
import type { EmbeddingStatus, Role } from "../shared/types/domain";

// 사내 문서 조회와 관리자용 검색 데이터 관리 화면
const EMBEDDING_STATUS_LABELS: Record<EmbeddingStatus, string> = {
  PENDING: "검색 준비 대기",
  COMPLETED: "검색 준비 완료",
  FAILED: "검색 데이터 생성 실패",
};

type DocumentsPageProps = {
  userRole?: Role;
};

export function DocumentsPage({ userRole }: DocumentsPageProps) {
  const queryClient = useQueryClient();
  const [title, setTitle] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [selectedDocumentId, setSelectedDocumentId] = useState<string | null>(null);
  const [documentError, setDocumentError] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const documentsQuery = useQuery({ queryKey: ["documents"], queryFn: listDocuments });
  const chunksQuery = useQuery({
    queryKey: ["documents", selectedDocumentId, "chunks"],
    queryFn: () => listDocumentChunks(selectedDocumentId ?? ""),
    enabled: Boolean(selectedDocumentId),
  });

  // 문서 처리 후 목록의 검색 준비 상태와 관리자 감사 로그를 함께 갱신
  const invalidateDocuments = () => {
    void queryClient.invalidateQueries({ queryKey: ["documents"] });
    void queryClient.invalidateQueries({ queryKey: ["audit-logs"] });
  };
  const actionOptions = {
    onMutate: () => setDocumentError(null),
    onError: (error: Error) => setDocumentError(error instanceof ApiError ? error.message : "문서 처리에 실패했습니다."),
  };
  const uploadMutation = useMutation({
    ...actionOptions,
    mutationFn: ({ nextTitle, nextFile }: { nextTitle: string; nextFile: File }) =>
      uploadDocument(nextTitle, nextFile),
    onSuccess: (document) => {
      setTitle("");
      setFile(null);
      if (fileInputRef.current) fileInputRef.current.value = "";
      setSelectedDocumentId(document.id);
      invalidateDocuments();
    },
  });
  const deleteMutation = useMutation({
    ...actionOptions,
    mutationFn: deleteDocument,
    onSuccess: (_, documentId) => {
      if (selectedDocumentId === documentId) setSelectedDocumentId(null);
      invalidateDocuments();
    },
  });
  const chunkMutation = useMutation({
    ...actionOptions,
    mutationFn: createDocumentChunks,
    onSuccess: invalidateDocuments,
  });
  const embeddingMutation = useMutation({
    ...actionOptions,
    mutationFn: createDocumentEmbeddings,
    onSuccess: invalidateDocuments,
  });

  function handleUpload(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (file && title) {
      uploadMutation.mutate({ nextTitle: title, nextFile: file });
    }
  }

  // 일반 사용자는 문서와 검색 상태를 조회하고, 변경 작업은 관리자만 수행
  const isAdmin = userRole === "ADMIN";
  const documents = documentsQuery.data ?? [];

  return (
    <section className="rounded-lg border border-zinc-200 bg-white p-5 shadow-[0_8px_24px_rgba(24,24,27,0.04)] sm:p-6">
      <h2 className="text-lg font-semibold text-zinc-950">문서</h2>
      {documentError && <p className="mt-3 text-sm text-red-600" role="alert">{documentError}</p>}
      {isAdmin && (
        <form className="mt-4 grid gap-3" onSubmit={handleUpload}>
          <Input
            onChange={(event) => setTitle(event.target.value)}
            placeholder="문서 제목"
            value={title}
          />
          <input
            ref={fileInputRef}
            accept=".txt,.md"
            className="rounded-md border border-slate-300 bg-white px-3 py-2 text-sm"
            onChange={(event) => setFile(event.target.files?.[0] ?? null)}
            type="file"
          />
          <Button disabled={!title || !file || uploadMutation.isPending} type="submit">
            문서 업로드
          </Button>
        </form>
      )}

      <div className="mt-5 grid gap-2">
        {documentsQuery.isLoading && <p className="text-sm text-zinc-500">문서를 불러오는 중입니다.</p>}
        {documentsQuery.isError && <p className="text-sm text-red-600">문서 목록 조회 실패</p>}
        {!documentsQuery.isLoading && !documentsQuery.isError && documents.length === 0 && (
          <p className="rounded-md bg-zinc-50 p-4 text-sm text-zinc-500">등록된 문서가 없습니다.</p>
        )}
        {documents.map((document) => (
          <div className="rounded-md border border-zinc-200 bg-zinc-50 p-3 text-sm" key={document.id}>
            <button className="text-left" onClick={() => setSelectedDocumentId(document.id)}>
              <span className="font-medium text-zinc-950">{document.title}</span>
              <span className="ml-2 text-xs text-zinc-500">{EMBEDDING_STATUS_LABELS[document.embeddingStatus]}</span>
              <p className="mt-1 text-xs text-zinc-500">{document.fileName}</p>
            </button>
            {isAdmin && (
              <div className="mt-3 flex flex-wrap gap-2">
                <Button
                  disabled={chunkMutation.isPending}
                  onClick={() => {
                    setSelectedDocumentId(document.id);
                    chunkMutation.mutate(document.id);
                  }}
                >
                  문서 분할
                </Button>
                <Button
                  className="bg-emerald-700"
                  disabled={embeddingMutation.isPending}
                  onClick={() => embeddingMutation.mutate(document.id)}
                >
                  검색 데이터 생성
                </Button>
                <Button
                  className="bg-red-700"
                  disabled={deleteMutation.isPending}
                  onClick={() => deleteMutation.mutate(document.id)}
                >
                  삭제
                </Button>
              </div>
            )}
          </div>
        ))}
      </div>

      {selectedDocumentId && (
        <div className="mt-5 rounded-md border border-zinc-200 p-3">
          <h3 className="text-sm font-semibold text-zinc-900">선택 문서 조각</h3>
          {chunksQuery.isError && <p className="mt-2 text-sm text-red-600">문서 조각 조회 실패</p>}
          <div className="mt-2 grid gap-2 text-xs text-zinc-600">
            {(chunksQuery.data ?? []).slice(0, 5).map((chunk) => (
              <div className="rounded bg-zinc-50 p-2" key={chunk.id}>
                문서 조각 #{chunk.chunkIndex} · 검색 데이터 {chunk.embeddingVector ? "있음" : "없음"}
                <p className="mt-1 line-clamp-2">{chunk.content}</p>
              </div>
            ))}
          </div>
        </div>
      )}
    </section>
  );
}
