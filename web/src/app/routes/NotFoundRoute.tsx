import { Link } from "react-router-dom";

import { Button } from "@/shared/ui/Button";
import { ErrorState } from "@/shared/ui/ErrorState";

export function NotFoundRoute() {
  return (
    <div className="mx-auto flex min-h-screen w-full max-w-4xl items-center px-6 py-10">
      <ErrorState
        description="Запрошенный экран не существует или был удалён."
        title="Маршрут не найден"
        action={
          <Link to="/">
            <Button>Вернуться к задачам</Button>
          </Link>
        }
      />
    </div>
  );
}
