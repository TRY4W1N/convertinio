import { APIError } from "@/shared/api/http";

export function isAPIError(value: unknown): value is APIError {
  return value instanceof APIError;
}
