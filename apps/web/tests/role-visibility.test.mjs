import assert from "node:assert/strict";
import { after, test } from "node:test";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { createServer } from "vite";

const server = await createServer({
  server: { middlewareMode: true, hmr: false, watch: null },
});
const { AppRouter } = await server.ssrLoadModule("/src/app/router.tsx");
const { DocumentsPage } = await server.ssrLoadModule("/src/pages/DocumentsPage.tsx");
const { LoginPage } = await server.ssrLoadModule("/src/pages/LoginPage.tsx");
const { RequestDetailPage } = await server.ssrLoadModule("/src/pages/RequestDetailPage.tsx");
const { RequestsPage } = await server.ssrLoadModule("/src/pages/RequestsPage.tsx");
after(() => server.close());

const request = {
  id: "request-1", requesterId: "employee-1", title: "Test request",
  content: "Request content", requestType: "GENERAL", status: "PENDING",
  amount: null, aiGenerated: false,
};

function createClient(role) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false, staleTime: Infinity } } });
  client.setQueryData(["auth", "me"], { id: "employee-1", role, name: "Test user" });
  client.setQueryData(["requests"], [request]);
  client.setQueryData(["requests", request.id], request);
  // Seed privileged caches too: hidden panels must not render cached data.
  client.setQueryData(["approvals", "pending"], [request]);
  client.setQueryData(["audit-logs"], []);
  client.setQueryData(["documents"], [{
    id: "document-1", title: "Shared policy", fileName: "policy.txt", embeddingStatus: "COMPLETED",
  }]);
  return client;
}

function render(client, component, props = {}) {
  return renderToStaticMarkup(createElement(QueryClientProvider, { client }, createElement(component, props)));
}

test("logged-out header shows only the centered product identity", () => {
  globalThis.localStorage = { getItem: () => null };
  const client = createClient("EMPLOYEE");
  try {
    const html = render(client, AppRouter);
    assert.match(html, /<button[^>]*aria-label="TaskPilot 새로고침"/);
    assert.ok(html.includes('src="/taskpilot-logo.svg"'));
    assert.ok(!html.includes(">T</div>"));
    assert.ok(html.includes("justify-center"));
    assert.ok(!html.includes("시스템 정상"));
    assert.ok(!html.includes("시스템 확인 중"));
    assert.ok(!html.includes("업무 요청과 승인 운영 콘솔"));
  } finally {
    client.clear();
    delete globalThis.localStorage;
  }
});

test("login form has visible field labels and an accessible mode switch", () => {
  const client = createClient("EMPLOYEE");
  try {
    const html = render(client, LoginPage, { onLogin: () => {} });
    assert.match(html, /<label[^>]*for="login-email"[^>]*>.*이메일.*<input[^>]*id="login-email"/s);
    assert.match(html, /<label[^>]*for="login-password"[^>]*>.*비밀번호.*<input[^>]*id="login-password"/s);
    assert.ok(html.includes('aria-pressed="true"'));
    assert.ok(html.includes('aria-pressed="false"'));
  } finally {
    client.clear();
  }
});

test("request panel shows the latest three requests and an all-requests trigger", () => {
  const client = createClient("EMPLOYEE");
  client.setQueryData(["requests"], Array.from({ length: 5 }, (_, index) => ({
    ...request,
    id: `request-${index + 1}`,
    title: `Recent request ${index + 1}`,
  })));
  try {
    const html = render(client, RequestsPage, { onSelectRequest: () => {} });
    for (const index of [1, 2, 3]) assert.ok(html.includes(`Recent request ${index}`));
    for (const index of [4, 5]) assert.ok(!html.includes(`Recent request ${index}`));
    assert.ok(html.includes(">전체 5건 보기</button>"));
    assert.ok(!html.includes('aria-label="업무 요청 새로고침"'));
    assert.ok(!html.includes('aria-live="polite"'));
  } finally {
    client.clear();
  }
});

test("request rows use semantic status colors and only mark AI-generated requests", () => {
  const client = createClient("EMPLOYEE");
  client.setQueryData(["requests"], [
    { ...request, id: "pending", title: "Pending request", status: "PENDING" },
    { ...request, id: "approved", title: "Approved request", status: "APPROVED", aiGenerated: true },
    { ...request, id: "rejected", title: "Rejected request", status: "REJECTED" },
  ]);
  try {
    const html = render(client, RequestsPage, { onSelectRequest: () => {} });
    assert.ok(html.includes("bg-amber-50"));
    assert.ok(html.includes("bg-emerald-50"));
    assert.ok(html.includes("bg-red-50"));
    assert.equal((html.match(/AI 생성/g) ?? []).length, 1);
    assert.ok(!html.includes("AI 생성 여부"));
  } finally {
    client.clear();
  }
});

test("documents panel has a consistent card and a clear empty state", () => {
  const client = createClient("EMPLOYEE");
  client.setQueryData(["documents"], []);
  try {
    const html = render(client, DocumentsPage, { userRole: "EMPLOYEE" });
    assert.ok(html.includes("rounded-lg"));
    assert.ok(html.includes("shadow-[0_8px_24px_rgba(24,24,27,0.04)]"));
    assert.ok(html.includes("등록된 문서가 없습니다."));
  } finally {
    client.clear();
  }
});

for (const [role, roleLabel] of [["EMPLOYEE", "일반 사용자"], ["APPROVER", "승인 담당자"], ["ADMIN", "관리자"]]) {
  test(`${role}: panels follow role and AI appears before documents`, () => {
    globalThis.localStorage = { getItem: () => "test-only-token" };
    const client = createClient(role);
    try {
      const html = render(client, AppRouter);
      assert.ok(html.includes(">AI 초안 요청</button>"));
      assert.ok(html.includes(">문서 내용 검색</button>"));
      assert.ok(html.includes("xl:min-h-[400px]"));
      assert.ok(html.includes("xl:min-h-48"));
      assert.ok(html.includes("xl:mt-2"));
      assert.ok(html.includes("xl:mt-10"));
      assert.ok(html.includes("xl:mt-4"));
      assert.ok(html.includes(`Test user · ${roleLabel}`));
      assert.ok(!html.includes(`Test user · ${role}`));
      assert.ok(html.includes("신규 입사자 장비로 사용할 모니터 10대를 대당 30만 원에 구매하려고 합니다."));
      assert.ok(html.includes("Shared policy"), "all roles can view documents");
      assert.equal(html.includes("승인 대기 1건"), role !== "EMPLOYEE");
      assert.equal(html.includes("감사 로그"), role === "ADMIN");
      assert.equal(html.includes('type="file"'), role === "ADMIN");
      assert.equal(html.includes("문서 분할"), role === "ADMIN");
      assert.equal(html.includes("검색 데이터 생성</button>"), role === "ADMIN");
      assert.equal(html.includes(">삭제</button>"), role === "ADMIN");
      const headings = [...html.matchAll(/<h2[^>]*>(.*?)<\/h2>/g)].map((match) => match[1]);
      assert.ok(headings.indexOf("업무 요청") < headings.indexOf("AI 어시스턴트"));
      assert.ok(headings.indexOf("AI 어시스턴트") < headings.indexOf("요청 상세"));
      assert.ok(headings.indexOf("요청 상세") < headings.indexOf("문서"));
      if (role === "EMPLOYEE") {
        assert.equal(client.getQueryCache().find({ queryKey: ["approvals", "pending"] }).options.enabled, false);
      }
    } finally {
      client.clear();
      delete globalThis.localStorage;
    }
  });
}

for (const role of ["EMPLOYEE", "APPROVER", "ADMIN", undefined]) {
  test(`${role ?? "unknown"}: approval controls require a confirmed approval role`, () => {
    const client = createClient(role);
    try {
      const html = render(client, RequestDetailPage, {
        requestId: request.id, onSelectRequest: () => {},
        currentUser: role ? { id: "employee-1", role } : undefined,
      });
      const canApprove = role === "ADMIN" || role === "APPROVER";
      assert.equal(html.includes(">승인</button>"), canApprove);
      assert.equal(html.includes('placeholder="반려 사유"'), canApprove);
      assert.equal(html.includes("승인 대기 목록"), canApprove);
      assert.equal(client.getQueryCache().find({ queryKey: ["approvals", "pending"] }).options.enabled, canApprove);
    } finally {
      client.clear();
    }
  });
}

test("admin reviewing another user's request sees approval but no owner actions", () => {
  const client = createClient("ADMIN");
  try {
    const html = render(client, RequestDetailPage, {
      requestId: request.id, onSelectRequest: () => {}, currentUser: { id: "admin-1", role: "ADMIN" },
    });
    assert.ok(html.includes(">승인</button>"));
    assert.ok(!html.includes(">제출</button>"));
    assert.ok(!html.includes(">취소</button>"));
    assert.ok(!html.includes('placeholder="초안 제목 수정"'));
  } finally {
    client.clear();
  }
});

for (const status of ["DRAFT", "PENDING", "APPROVED", "CANCELLED"]) {
  test(`owner retains request controls for ${status}`, () => {
    const client = createClient("EMPLOYEE");
    client.setQueryData(["requests", request.id], { ...request, status });
    try {
      const html = render(client, RequestDetailPage, {
        requestId: request.id, onSelectRequest: () => {}, currentUser: { id: "employee-1", role: "EMPLOYEE" },
      });
      assert.equal(html.includes('placeholder="초안 제목 수정"'), status === "DRAFT");
      for (const [label, allowed] of [["제출", status === "DRAFT"], ["취소", ["DRAFT", "PENDING"].includes(status)]]) {
        const button = html.match(new RegExp(`<button([^>]*)>${label}</button>`));
        assert.ok(button, `${label} remains available to the owner`);
        assert.equal(button[1].includes('disabled=""'), !allowed);
      }
    } finally {
      client.clear();
    }
  });
}
