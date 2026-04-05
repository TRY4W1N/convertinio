export class APIError extends Error {
  status: number;
  code: string;

  constructor(status: number, code: string) {
    super(code);
    this.status = status;
    this.code = code;
  }
}

function isJsonResponse(response: Response) {
  return (
    response.headers.get("content-type")?.includes("application/json") ?? false
  );
}

async function parseError(response: Response) {
  if (isJsonResponse(response)) {
    const body = (await response.json()) as { code?: string; detail?: string };
    return new APIError(
      response.status,
      body.code ?? body.detail ?? "request_failed",
    );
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
