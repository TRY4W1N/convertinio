import { Button } from "@/shared/ui/Button";
import { useTheme } from "@/app/providers/useTheme";

export function ThemeToggle() {
  const { setTheme, theme } = useTheme();
  const nextTheme = theme === "light" ? "dark" : "light";

  return (
    <Button onClick={() => setTheme(nextTheme)} size="sm" variant="secondary">
      {theme === "light" ? "Тёмная тема" : "Светлая тема"}
    </Button>
  );
}
