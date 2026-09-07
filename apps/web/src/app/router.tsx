import { useQuery, useQueryClient } from "@tanstack/react-query";
import { AiAssistantPage } from "../pages/AiAssistantPage";
import { AuditLogsPage } from "../pages/AuditLogsPage";
import { DashboardPage } from "../pages/DashboardPage";
import { DocumentsPage } from "../pages/DocumentsPage";
import { LoginPage } from "../pages/LoginPage";
import { RequestDetailPage } from "../pages/RequestDetailPage";
import { RequestsPage } from "../pages/RequestsPage";
import { getMe } from "../features/auth/api";
import { clearAccessToken, getAccessToken } from "../shared/api/apiClient";
import { useEffect, useState } from "react";

// 로그인 상태와 사용자 권한에 따른 전체 화면 구성
export function AppRouter() {
  const queryClient = useQueryClient();
  const [isAuthenticated, setIsAuthenticated] = useState(() => Boolean(getAccessToken()));
  const [selectedRequestId, setSelectedRequestId] = useState<string | null>(null);

  useEffect(() => {
    // API 계층에서 토큰이 만료되면 발생시키는 이벤트를 화면 인증 상태와 동기화
    function syncAuth() {
      setIsAuthenticated(Boolean(getAccessToken()));
    }
    window.addEventListener("taskpilot:auth-changed", syncAuth);
    return () => window.removeEventListener("taskpilot:auth-changed", syncAuth);
  }, []);

  const meQuery = useQuery({
    queryKey: ["auth", "me"],
    queryFn: getMe,
    enabled: isAuthenticated,
    retry: false,
  });

  function handleLogout() {
    // 다른 사용자 데이터가 남지 않도록 로그아웃할 때 서버 상태 캐시도 함께 비워둠
    clearAccessToken();
    setIsAuthenticated(false);
    setSelectedRequestId(null);
    queryClient.clear();
  }

  return (
    <div className="min-h-screen bg-zinc-100 text-zinc-950">
      <DashboardPage onLogout={handleLogout} user={meQuery.data ?? null} />
      <main
        className={isAuthenticated
          ? "mx-auto grid max-w-7xl gap-4 px-4 py-6 sm:px-6"
          : "grid min-h-[calc(100vh-73px)] place-items-center px-4 py-10"}
      >
        {!isAuthenticated ? (
          <LoginPage onLogin={() => setIsAuthenticated(true)} />
        ) : (
          <>
            {meQuery.isError && (
              <section className="rounded-md border border-red-200 bg-red-50 p-4 text-sm text-red-700">
                로그인 정보 확인에 실패했습니다. 다시 로그인해주세요.
              </section>
            )}
            <div className="grid items-start gap-4 xl:grid-cols-[minmax(0,1.2fr)_minmax(360px,0.8fr)]">
              <RequestsPage onSelectRequest={setSelectedRequestId} />
              <AiAssistantPage onDraftCreated={(id) => setSelectedRequestId(id)} />
            </div>
            <RequestDetailPage
              key={selectedRequestId ?? "empty"}
              currentUser={meQuery.data}
              onSelectRequest={setSelectedRequestId}
              requestId={selectedRequestId}
            />
            <DocumentsPage userRole={meQuery.data?.role} />
            {/* 감사 로그는 관리자에게만 노출하고 실제 권한은 백엔드에서 다시 검사한다. */}
            {meQuery.data?.role === "ADMIN" && (
              <AuditLogsPage userRole={meQuery.data?.role} />
            )}
          </>
        )}
      </main>
    </div>
  );
}
