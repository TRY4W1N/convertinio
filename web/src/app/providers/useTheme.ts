import { useContext } from "react";

import { ThemeContext } from "@/app/providers/theme-provider";

export function useTheme() {
  const value = useContext(ThemeContext);

  if (!value) {
    throw new Error("useTheme must be used inside ThemeProvider");
  }

  return value;
}
