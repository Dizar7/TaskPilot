import { useQuery } from "@tanstack/react-query";

import { apiClient } from "../api/apiClient";
import type { HealthResponse } from "../types/api";

export function useHealth() {
  return useQuery({
    queryKey: ["health"],
    queryFn: () => apiClient<HealthResponse>("/health"),
    retry: 1,
  });
}
