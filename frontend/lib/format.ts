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

/** 정렬하지 않은 값의 분위수. 값 사이는 직선으로 잇는다. */
export function quantile(values: number[], q: number): number {
  const sorted = [...values].sort((a, b) => a - b);
  const position = (sorted.length - 1) * q;
  const low = Math.floor(position);
  const high = Math.ceil(position);
  return sorted[low] + (sorted[high] - sorted[low]) * (position - low);
}
