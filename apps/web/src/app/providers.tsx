import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import type { PropsWithChildren } from "react";
import { useState } from "react";

// React Query 전역 설정
export function AppProviders({ children }: PropsWithChildren) {
  // 렌더링마다 캐시가 초기화되지 않도록 QueryClient 인스턴스를 최초 한 번만 만듬
  const [queryClient] = useState(() => new QueryClient());

  return <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>;
}
