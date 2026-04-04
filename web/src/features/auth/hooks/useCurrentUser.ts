import { useQuery } from "@tanstack/react-query";

import { getCurrentUser } from "@/features/auth/api/auth";

export function useCurrentUser() {
  return useQuery({
    queryFn: getCurrentUser,
    queryKey: ["session"],
  });
}
