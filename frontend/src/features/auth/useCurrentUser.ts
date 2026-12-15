import { useQuery } from "@tanstack/react-query";
import { api, ApiError } from "../../api/client";
import type { UserSummary } from "../../types/api";

export function useCurrentUser() {
  return useQuery({
    queryKey: ["current-user"],
    queryFn: () => api<UserSummary>("/auth/me"),
    retry: (count, error) => !(error instanceof ApiError && error.status === 401) && count < 2,
  });
}
