import { useMutation, useQueryClient } from "@tanstack/react-query";
import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";
import { Link, useLocation, useNavigate } from "react-router-dom";

import { login } from "@/features/auth/api/auth";
import type { AuthFormValues } from "@/features/auth/schemas/auth";
import { authSchema } from "@/features/auth/schemas/auth";
import { isAPIError } from "@/shared/lib/errors";
import { Button } from "@/shared/ui/Button";
import { Card } from "@/shared/ui/Card";
import { FieldError } from "@/shared/ui/FieldError";
import { Input } from "@/shared/ui/Input";
import { PasswordField } from "@/shared/ui/PasswordField";

type LoginState = {
  from?: string;
};

export function LoginPage() {
  const location = useLocation();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const form = useForm<AuthFormValues>({
    defaultValues: {
      email: "",
      password: "",
    },
    resolver: zodResolver(authSchema),
  });
  const mutation = useMutation({
    mutationFn: login,
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["session"] });
      const from = (location.state as LoginState | null)?.from ?? "/";
      void navigate(from, { replace: true });
    },
  });

  const onSubmit = form.handleSubmit((values) => mutation.mutate(values));
  const isInvalidCredentials =
    mutation.isError &&
    isAPIError(mutation.error) &&
    mutation.error.detail === "invalid_credentials";

  return (
    <Card className="p-6 md:p-8">
      <form
        className="space-y-5"
        onSubmit={(event) => {
          void onSubmit(event);
        }}
      >
        <div className="space-y-2">
          <h2 className="text-2xl font-semibold text-text-primary">Вход</h2>
          <p className="text-sm leading-6 text-text-secondary">
            Войдите в рабочее пространство и продолжите работу с задачами.
          </p>
        </div>

        <div className="space-y-4">
          <label className="block space-y-2">
            <span className="text-sm font-medium text-text-primary">Email</span>
            <Input placeholder="name@example.com" {...form.register("email")} />
            <FieldError message={form.formState.errors.email?.message} />
          </label>

          <label className="block space-y-2">
            <span className="text-sm font-medium text-text-primary">
              Пароль
            </span>
            <PasswordField
              placeholder="Введите пароль"
              {...form.register("password")}
            />
            <FieldError message={form.formState.errors.password?.message} />
          </label>
        </div>

        {isInvalidCredentials ? (
          <div className="rounded-2xl bg-error/10 px-4 py-3 text-sm text-error">
            Неверный email или пароль.
          </div>
        ) : null}
        {mutation.isError && !isInvalidCredentials ? (
          <div className="rounded-2xl bg-error/10 px-4 py-3 text-sm text-error">
            Не удалось выполнить вход. Повторите попытку.
          </div>
        ) : null}

        <Button disabled={mutation.isPending} fullWidth type="submit">
          {mutation.isPending ? "Входим..." : "Войти"}
        </Button>

        <p className="text-sm text-text-secondary">
          Нет аккаунта?{" "}
          <Link className="font-medium text-accent" to="/register">
            Зарегистрироваться
          </Link>
        </p>
      </form>
    </Card>
  );
}
