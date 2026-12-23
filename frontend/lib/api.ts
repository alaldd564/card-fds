export type Reason = { feature: string; text: string; contribution: number };

export type Transaction = {
  tx_id: string;
  card_id: string;
  ts: string;
  amount: number;
  category: string;
  category_name: string;
  merchant: string;
  score: number;
  alert: boolean;
};

export type HistoryItem = Pick<
  Transaction,
  "tx_id" | "ts" | "amount" | "category_name" | "merchant"
> & {
  // 심사 기간 전의 거래는 점수가 없어 null이다
  alert: boolean | null;
};

export type Detail = Transaction & {
  threshold: number;
  reasons: Reason[];
  history: HistoryItem[];
};

export type Meta = {
  model_version: string;
  threshold: number;
  missed_fraud_cost: number;
  false_alarm_cost: number;
  validation: { start: string; end: string; frauds: number; caught: number; alerts: number };
  total: number;
  alerts: number;
  cards: string[];
  categories: Record<string, string>;
};

export type ScoreResult = {
  score: number;
  threshold: number;
  alert: boolean;
  reasons: Reason[];
};

export class ApiError extends Error {}

async function read<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`/api/${path}`, init);
  } catch (error) {
    if (init?.signal?.aborted) throw error;
    throw new ApiError("서버에 연결하지 못했습니다. 네트워크를 확인하고 다시 시도하세요.");
  }
  if (response.ok) return response.json();
  const body = await response.json().catch(() => null);
  if (response.status === 422) {
    throw new ApiError("입력한 값을 확인하세요. 날짜는 2025년 12월 18일부터 31일까지입니다.");
  }
  if (response.status === 502) {
    throw new ApiError("점수 API가 응답하지 않습니다. API가 켜져 있는지 확인하고 다시 시도하세요.");
  }
  throw new ApiError(typeof body?.detail === "string" ? body.detail : "요청을 처리하지 못했습니다.");
}

export const getMeta = (signal: AbortSignal) => read<Meta>("meta", { signal });

export const getTransactions = (query: URLSearchParams, signal: AbortSignal) =>
  read<{ total: number; items: Transaction[] }>(`transactions?${query}`, { signal });

export const getDetail = (id: string, signal: AbortSignal) =>
  read<Detail>(`transactions/${encodeURIComponent(id)}`, { signal });

export const postScore = (body: {
  card_id: string;
  ts: string;
  amount: number;
  category: string;
}) =>
  read<ScoreResult>("score", {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify(body),
  });
