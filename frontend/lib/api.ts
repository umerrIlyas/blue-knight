import type {
  ChatPage,
  ChatTurn,
  Criteria,
  CriteriaVersion,
  SearchConfig,
} from "./types";

/** Mirrors the backend's structured error body `{ error: { code, message, request_id } }`. */
export class ApiError extends Error {
  status: number;
  code: string;
  requestId?: string;
  constructor(status: number, code: string, message: string, requestId?: string) {
    super(message);
    this.status = status;
    this.code = code;
    this.requestId = requestId;
  }
}

async function request<T>(
  token: string,
  method: string,
  path: string,
  body?: unknown,
): Promise<{ data: T; etag: string | null }> {
  if (!token) throw new ApiError(401, "unauthorized", "No bearer token set.");
  const headers: Record<string, string> = { Authorization: `Bearer ${token}` };
  if (body !== undefined) headers["Content-Type"] = "application/json";

  const res = await fetch(`/api${path}`, {
    method,
    headers,
    body: body !== undefined ? JSON.stringify(body) : undefined,
  });

  let json: unknown = null;
  try {
    json = await res.json();
  } catch {
    /* empty body */
  }

  if (!res.ok) {
    const err = (json as { error?: { code: string; message: string; request_id?: string } })
      ?.error;
    throw new ApiError(
      res.status,
      err?.code ?? String(res.status),
      err?.message ?? res.statusText,
      err?.request_id,
    );
  }
  return { data: json as T, etag: res.headers.get("ETag") };
}

export const api = {
  createConfig: (token: string) =>
    request<SearchConfig>(token, "POST", "/search-configurations"),

  listChat: (token: string, configId: number, limit = 200) =>
    request<ChatPage>(token, "GET", `/${configId}/chat?limit=${limit}`),

  sendMessage: (token: string, configId: number, content: string) =>
    request<ChatTurn>(token, "POST", `/${configId}/chat`, { content }),

  getCriteria: (token: string, configId: number) =>
    request<Criteria>(token, "GET", `/${configId}/criteria`),

  listVersions: (token: string, configId: number) =>
    request<CriteriaVersion[]>(token, "GET", `/${configId}/criteria/versions`),

  getVersion: (token: string, configId: number, version: number) =>
    request<CriteriaVersion>(token, "GET", `/${configId}/criteria/versions/${version}`),

  revert: (token: string, configId: number, version: number) =>
    request<CriteriaVersion>(token, "POST", `/${configId}/criteria/revert/${version}`),
};
