const money = new Intl.NumberFormat("en-US", { style: "currency", currency: "USD" });

export const formatMoney = (value: number) => money.format(value);

/** 확률을 0%나 100%로 반올림하지 않는다. 확신으로 읽히기 때문이다. */
export function formatRisk(score: number): string {
  const percent = score * 100;
  if (percent < 0.1) return "0.1% 미만";
  if (percent > 99.9) return "99.9% 초과";
  return `${percent.toFixed(percent < 10 || percent > 99 ? 1 : 0)}%`;
}

// API는 시간대 없는 시각을 준다. 브라우저 시간대로 바꾸지 않고 적힌 그대로 보여준다
export function formatTime(ts: string): string {
  const [date, time] = ts.split("T");
  const [, month, day] = date.split("-").map(Number);
  return `${month}월 ${day}일 ${time.slice(0, 5)}`;
}

export const toMillis = (ts: string) => Date.parse(`${ts}Z`);

export const formatDay = (ts: string) => {
  const [, month, day] = ts.slice(0, 10).split("-").map(Number);
  return `${month}/${day}`;
};

export const formatClock = (ts: string) => ts.slice(11, 16);

/** 0~1 확률을 로짓 눈금의 0~100 위치로 옮긴다. 양 끝의 작은 차이도 보이게 하기 위해서다. */
export function logitPosition(score: number): number {
  const edge = 0.0001;
  const clamped = Math.min(1 - edge, Math.max(edge, score));
  const logit = (p: number) => Math.log(p / (1 - p));
  return ((logit(clamped) - logit(edge)) / (2 * logit(1 - edge))) * 100;
}
