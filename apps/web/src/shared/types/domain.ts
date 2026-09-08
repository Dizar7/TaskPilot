// 프론트엔드에서 공통으로 사용하는 API 데이터 타입
export type Role = "EMPLOYEE" | "APPROVER" | "ADMIN";

export type AuthUser = {
  id: string;
  email: string;
  name: string;
  dateOfBirth: string | null;
  role: Role;
};

export type LoginResponse = {
  access_token: string;
  token_type: string;
};

export type RequestType = "PURCHASE" | "VACATION" | "EQUIPMENT" | "GENERAL";
export type RequestStatus = "DRAFT" | "PENDING" | "APPROVED" | "REJECTED" | "CANCELLED";

export type WorkRequest = {
  id: string;
  requesterId: string;
  requestType: RequestType;
  title: string;
  content: string;
  amount: string | number | null;
  status: RequestStatus;
  aiGenerated: boolean;
  createdAt: string;
  updatedAt: string;
};

export type EmbeddingStatus = "PENDING" | "COMPLETED" | "FAILED";

export type DocumentItem = {
  id: string;
  title: string;
  fileName: string;
  content: string;
  uploadedBy: string;
  embeddingStatus: EmbeddingStatus;
  createdAt: string;
  updatedAt: string;
};

export type DocumentChunk = {
  id: string;
  documentId: string;
  chunkIndex: number;
  content: string;
  embeddingVector: number[] | null;
  createdAt: string;
};

export type RagReference = {
  documentId: string;
  documentTitle: string;
  chunkId: string;
  chunkIndex: number;
  contentPreview: string;
};

export type AiAskResponse = {
  answer: string;
  references: RagReference[];
};

export type AuditLog = {
  id: string;
  userId: string | null;
  action: string;
  targetType: string;
  targetId: string | null;
  detail: string | null;
  createdAt: string;
};
