import { useMutation } from "@tanstack/react-query";
import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";
import { Link, useNavigate } from "react-router-dom";

import { register } from "@/features/auth/api/auth";
import type { AuthFormValues } from "@/features/auth/schemas/auth";
import { authSchema } from "@/features/auth/schemas/auth";
import { isAPIError } from "@/shared/lib/errors";
import { Button } from "@/shared/ui/Button";
import { Card } from "@/shared/ui/Card";
import { FieldError } from "@/shared/ui/FieldError";
import { Input } from "@/shared/ui/Input";
import { PasswordField } from "@/shared/ui/PasswordField";

export function RegisterPage() {
  const navigate = useNavigate();
  const form = useForm<AuthFormValues>({
    defaultValues: {
      email: "",
      password: "",
    },
    resolver: zodResolver(authSchema),
  });
  const mutation = useMutation({
    mutationFn: register,
    onSuccess: () => {
      void navigate("/login", { replace: true });
    },
  });
  const onSubmit = form.handleSubmit((values) => mutation.mutate(values));
  const isUserExists =
    mutation.isError &&
    isAPIError(mutation.error) &&
    mutation.error.detail === "user_already_exists";

  return (
    <Card className="p-6 md:p-8">
      <form
        className="space-y-5"
        onSubmit={(event) => {
          void onSubmit(event);
        }}
      >
        <div className="space-y-2">
          <h2 className="text-2xl font-semibold text-text-primary">
            Регистрация
          </h2>
          <p className="text-sm leading-6 text-text-secondary">
            Создайте отдельную web-сессию для работы с задачами и результатами.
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
              placeholder="Придумайте пароль"
              {...form.register("password")}
            />
            <FieldError message={form.formState.errors.password?.message} />
          </label>
        </div>

        {isUserExists ? (
          <div className="rounded-2xl bg-error/10 px-4 py-3 text-sm text-error">
            Пользователь с таким email уже существует.
          </div>
        ) : null}
        {mutation.isError && !isUserExists ? (
          <div className="rounded-2xl bg-error/10 px-4 py-3 text-sm text-error">
            Не удалось завершить регистрацию. Повторите попытку.
          </div>
        ) : null}

        <Button disabled={mutation.isPending} fullWidth type="submit">
          {mutation.isPending ? "Создаём..." : "Создать аккаунт"}
        </Button>

        <p className="text-sm text-text-secondary">
          Уже есть аккаунт?{" "}
          <Link className="font-medium text-accent" to="/login">
            Перейти ко входу
          </Link>
        </p>
      </form>
    </Card>
  );
}
