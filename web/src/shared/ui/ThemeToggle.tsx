import { Button } from "@/shared/ui/Button";
import { useTheme } from "@/app/providers/useTheme";

export function ThemeToggle() {
  const { setTheme, theme } = useTheme();
  const nextTheme = theme === "light" ? "dark" : "light";
  const label =
    theme === "light" ? "Включить тёмную тему" : "Включить светлую тему";

  return (
    <Button
      aria-label={label}
      className="w-9 px-0"
      onClick={() => setTheme(nextTheme)}
      size="sm"
      title={label}
      variant="secondary"
    >
      {theme === "light" ? (
        <svg
          aria-hidden="true"
          className="h-4 w-4"
          fill="none"
          stroke="currentColor"
          strokeLinecap="round"
          strokeLinejoin="round"
          strokeWidth="1.8"
          viewBox="0 0 24 24"
        >
          <path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8Z" />
        </svg>
      ) : (
        <svg
          aria-hidden="true"
          className="h-4 w-4"
          fill="none"
          stroke="currentColor"
          strokeLinecap="round"
          strokeLinejoin="round"
          strokeWidth="1.8"
          viewBox="0 0 24 24"
        >
          <circle cx="12" cy="12" r="4" />
          <path d="M12 2v2.5" />
          <path d="M12 19.5V22" />
          <path d="M4.9 4.9l1.8 1.8" />
          <path d="M17.3 17.3l1.8 1.8" />
          <path d="M2 12h2.5" />
          <path d="M19.5 12H22" />
          <path d="M4.9 19.1l1.8-1.8" />
          <path d="M17.3 6.7l1.8-1.8" />
        </svg>
      )}
    </Button>
  );
}
