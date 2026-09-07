import { apiClient } from "../../../shared/api/apiClient";
import type { DocumentChunk, DocumentItem } from "../../../shared/types/domain";

export function listDocuments() {
  return apiClient<DocumentItem[]>("/documents");
}

export function getDocument(documentId: string) {
  return apiClient<DocumentItem>(`/documents/${documentId}`);
}

export function uploadDocument(title: string, file: File) {
  const formData = new FormData();
  formData.append("title", title);
  formData.append("file", file);
  return apiClient<DocumentItem>("/documents", { method: "POST", body: formData });
}

export function deleteDocument(documentId: string) {
  return apiClient<void>(`/documents/${documentId}`, { method: "DELETE" });
}

export function createDocumentChunks(documentId: string) {
  return apiClient<DocumentChunk[]>(`/documents/${documentId}/chunks`, { method: "POST" });
}

export function listDocumentChunks(documentId: string) {
  return apiClient<DocumentChunk[]>(`/documents/${documentId}/chunks`);
}

export function createDocumentEmbeddings(documentId: string) {
  return apiClient<DocumentItem>(`/documents/${documentId}/embeddings`, { method: "POST" });
}
