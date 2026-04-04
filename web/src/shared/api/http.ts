export class APIError extends Error {
  status: number;
  detail: string;

  constructor(status: number, detail: string) {
    super(detail);
    this.status = status;
    this.detail = detail;
  }
}

function isJsonResponse(response: Response) {
  return (
    response.headers.get("content-type")?.includes("application/json") ?? false
  );
}

async function parseError(response: Response) {
  if (isJsonResponse(response)) {
    const body = (await response.json()) as { detail?: string };
    return new APIError(response.status, body.detail ?? "request_failed");
  }

  return new APIError(response.status, response.statusText || "request_failed");
}

export async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, {
    credentials: "include",
    ...init,
  });

  if (!response.ok) {
    throw await parseError(response);
  }

  if (response.status === 204) {
    return undefined as T;
  }

  if (!isJsonResponse(response)) {
    return undefined as T;
  }

  return (await response.json()) as T;
}
