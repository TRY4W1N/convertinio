import { QueryClient } from "@tanstack/react-query";

export function createQueryClient() {
  return new QueryClient({
    defaultOptions: {
      queries: {
        refetchOnWindowFocus: false,
        retry(failureCount, error) {
          if (typeof error === "object" && error && "status" in error) {
            const status = Reflect.get(error, "status");
            if (status === 401 || status === 404 || status === 409) {
              return false;
            }
          }

          return failureCount < 1;
        },
        staleTime: 15_000,
      },
    },
  });
}

export const queryClient = createQueryClient();
