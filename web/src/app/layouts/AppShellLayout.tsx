import {
  Outlet,
  NavLink,
  useLocation,
  Navigate,
  useNavigate,
} from "react-router-dom";
import { useMutation, useQueryClient } from "@tanstack/react-query";

import { useCurrentUser } from "@/features/auth/hooks/useCurrentUser";
import { logout } from "@/features/auth/api/auth";
import { APP_NAME } from "@/shared/config/constants";
import { isAPIError } from "@/shared/lib/errors";
import { Button } from "@/shared/ui/Button";
import { ErrorState } from "@/shared/ui/ErrorState";
import { LoadingState } from "@/shared/ui/LoadingState";
import { ThemeToggle } from "@/shared/ui/ThemeToggle";
import { UserMenu } from "@/shared/ui/UserMenu";
import { cn } from "@/shared/lib/cn";

const navigationItems = [
  { label: "Задачи", to: "/" },
  { label: "Новая задача", to: "/new" },
];

function getNavigationTitle(pathname: string) {
  if (pathname === "/") {
    return "Задачи";
  }
  if (pathname === "/new") {
    return "Создание задачи";
  }
  if (pathname.startsWith("/task/")) {
    return "Карточка задачи";
  }
  return "Рабочее пространство";
}

export function AppShellLayout() {
  const location = useLocation();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const sessionQuery = useCurrentUser();
  const logoutMutation = useMutation({
    mutationFn: logout,
    onSettled: () => {
      queryClient.clear();
      void navigate("/login", { replace: true });
    },
  });

  if (sessionQuery.isPending) {
    return (
      <div className="mx-auto flex min-h-screen w-full max-w-6xl items-center px-6 py-10">
        <LoadingState description="Проверяем web-сессию и подготавливаем рабочую область." />
      </div>
    );
  }

  if (sessionQuery.isError) {
    if (isAPIError(sessionQuery.error) && sessionQuery.error.status === 401) {
      const from = `${location.pathname}${location.search}${location.hash}`;
      return <Navigate replace state={{ from }} to="/login" />;
    }

    return (
      <div className="mx-auto flex min-h-screen w-full max-w-6xl items-center px-6 py-10">
        <ErrorState
          description="Не удалось восстановить текущую web-сессию."
          title="Рабочая область недоступна"
          action={
            <Button
              onClick={() => {
                void sessionQuery.refetch();
              }}
              variant="secondary"
            >
              Повторить
            </Button>
          }
        />
      </div>
    );
  }

  return (
    <div className="min-h-screen px-4 py-4 md:px-6 md:py-6">
      <div className="mx-auto flex min-h-screen max-w-6xl flex-col gap-6">
        <header className="rounded-[32px] border border-border bg-surface/95 px-5 py-4 shadow-panel backdrop-blur md:px-6">
          <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
            <div className="flex flex-col gap-4 md:flex-row md:items-center md:gap-8">
              <div>
                <p className="text-xs uppercase tracking-[0.28em] text-text-muted">
                  {APP_NAME}
                </p>
                <div className="text-lg font-semibold text-text-primary">
                  {getNavigationTitle(location.pathname)}
                </div>
              </div>
              <nav className="flex flex-wrap gap-2">
                {navigationItems.map((item) => (
                  <NavLink
                    className={({ isActive }) =>
                      cn(
                        "rounded-full px-4 py-2 text-sm font-medium transition",
                        isActive
                          ? "bg-accent text-white"
                          : "bg-surface-elevated text-text-secondary hover:bg-surface",
                      )
                    }
                    end={item.to === "/"}
                    key={item.to}
                    to={item.to}
                  >
                    {item.label}
                  </NavLink>
                ))}
              </nav>
            </div>
            <div className="flex flex-col gap-3 md:flex-row md:items-center">
              <ThemeToggle />
              <UserMenu
                email={sessionQuery.data.email}
                isPending={logoutMutation.isPending}
                onLogout={() => logoutMutation.mutate()}
              />
            </div>
          </div>
        </header>
        <main className="flex-1">
          <Outlet context={{ currentUser: sessionQuery.data }} />
        </main>
      </div>
    </div>
  );
}
