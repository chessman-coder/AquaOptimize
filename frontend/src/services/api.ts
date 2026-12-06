import axios from "axios";

export const api = axios.create({
  baseURL:
    import.meta.env.VITE_API_BASE_URL ??
    (import.meta.env.DEV ? "http://127.0.0.1:8000" : "/"),
  headers: {
    "Content-Type": "application/json",
  },
});

export function getApiErrorMessage(error: unknown, fallback: string): string {
  if (!axios.isAxiosError(error)) {
    return error instanceof Error ? error.message : fallback;
  }

  const detail: unknown = error.response?.data?.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    return detail
      .map((item) => {
        if (typeof item !== "object" || item === null) return String(item);
        const validationError = item as { loc?: unknown[]; msg?: unknown };
        const location = validationError.loc?.slice(1).join(".");
        return `${location ? `${location}: ` : ""}${String(validationError.msg ?? "Invalid value")}`;
      })
      .join("; ");
  }

  return error.message || fallback;
}
