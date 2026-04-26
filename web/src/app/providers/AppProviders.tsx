import type { PropsWithChildren } from "react";

import { QueryClientProvider, type QueryClient } from "@tanstack/react-query";

import { queryClient } from "@/app/providers/query-client";
import { ThemeProvider } from "@/app/providers/theme-provider";

type AppProvidersProps = PropsWithChildren<{
  client?: QueryClient;
}>;

export function AppProviders({
  children,
  client = queryClient,
}: AppProvidersProps) {
  return (
    <ThemeProvider>
      <QueryClientProvider client={client}>{children}</QueryClientProvider>
    </ThemeProvider>
  );
}
