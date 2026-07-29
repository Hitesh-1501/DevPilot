import { useThemeStore } from "../store/themeStore";

export const useTheme = () => {
  return useThemeStore();
};