"use client";

import { type PointerEvent, useState } from "react";

import type { HistoryItem, Transaction } from "@/lib/api";
import { formatClock, formatDay, formatMoney, formatTime, toMillis } from "@/lib/format";

const DAY = 86_400_000;
const COLUMNS = 31;
const HOURS = [0, 6, 12, 18, 24];
const SIZES = [10, 100, 1000];

// 넓이가 금액에 비례한다. 아주 작은 거래도 보이게 지름 4px에서 멈춘다
// 휴대폰에서는 --dot으로 함께 줄인다
const diameter = (amount: number) =>
  `max(4px, calc(var(--dot) * ${Math.min(1.8, Math.sqrt(amount / 1000)).toFixed(3)}))`;

type Props = { current: Transaction; history: HistoryItem[] };

export function MonthMap({ current, history }: Props) {
  const [active, setActive] = useState<HistoryItem | null>(null);

  const today = Math.floor(toMillis(current.ts) / DAY);
  const column = (ts: string) => COLUMNS - 1 - (today - Math.floor(toMillis(ts) / DAY));
  const x = (ts: string) => ((column(ts) + 0.5) / COLUMNS) * 100;
  const y = (ts: string) => ((toMillis(ts) % DAY) / DAY) * 100;
  // 큰 점이 작은 점을 가리지 않게 큰 것부터 그린다
  const bySize = [...history].sort((a, b) => b.amount - a.amount);
  const days = Array.from({ length: COLUMNS }, (_, i) =>
    new Date((today - (COLUMNS - 1 - i)) * DAY).toISOString(),
  );

  function track(event: PointerEvent<HTMLDivElement>) {
    const box = event.currentTarget.getBoundingClientRect();
    let nearest: HistoryItem | null = null;
    let best = 24;
    for (const item of history) {
      const distance = Math.hypot(
        box.left + (x(item.ts) / 100) * box.width - event.clientX,
        box.top + (y(item.ts) / 100) * box.height - event.clientY,
      );
      if (distance < best) [nearest, best] = [item, distance];
    }
    setActive(nearest);
  }

  const place = (item: HistoryItem) => ({
    left: `${x(item.ts)}%`,
    top: `${y(item.ts)}%`,
    width: diameter(item.amount),
    height: diameter(item.amount),
  });

  return (
    <figure className="map">
      <figcaption>
        <h3>이 카드의 한 달</h3>
        <ul className="legend" aria-hidden="true">
          {SIZES.map((size) => (
            <li key={size}>
              <span className="dot" style={{ width: diameter(size), height: diameter(size) }} />$
              {size.toLocaleString("en-US")}
            </li>
          ))}
          {history.some((item) => item.alert) && (
            <li>
              <span className="dot alert" style={{ width: diameter(100), height: diameter(100) }} />
              지난 경보
            </li>
          )}
        </ul>
      </figcaption>
      <p className="hidden">
        직전 30일 거래 {history.length}건을 날짜와 시각에 맞춰 찍은 그림입니다. 같은 내용이 아래
        표에 있습니다.
      </p>
      <div className="frame" aria-hidden="true">
        <div
          className="field"
          onPointerMove={track}
          onPointerDown={track}
          onPointerLeave={() => setActive(null)}
        >
          {HOURS.map((hour) => (
            <span key={hour} className="hour" style={{ top: `${(hour / 24) * 100}%` }}>
              <span>{hour}시</span>
            </span>
          ))}
          <span className="guide across" style={{ top: `${y(current.ts)}%` }} />
          <span className="guide down" style={{ left: `${x(current.ts)}%` }} />
          {bySize.map((item) => (
            <span
              key={item.tx_id}
              className={`dot${item.alert ? " alert" : ""}${item === active ? " active" : ""}`}
              style={place(item)}
            />
          ))}
          <span className={current.alert ? "dot now alert" : "dot now"} style={place(current)} />
          {active && (
            <span
              className="tip"
              data-side={x(active.ts) > 50 ? "left" : "right"}
              style={{ left: `${x(active.ts)}%`, top: `${y(active.ts)}%` }}
            >
              <strong>{formatMoney(active.amount)}</strong> {active.merchant}
              <br />
              {formatTime(active.ts)}, {active.category_name}
              {active.alert && ", 경보"}
            </span>
          )}
        </div>
        <div className="days">
          {days.map((day, i) =>
            (COLUMNS - 1 - i) % 7 === 0 ? (
              <span key={day} style={{ left: `${((i + 0.5) / COLUMNS) * 100}%` }}>
                {i === COLUMNS - 1 ? `${formatDay(day)} ${formatClock(current.ts)}` : formatDay(day)}
              </span>
            ) : null,
          )}
        </div>
      </div>
    </figure>
  );
}
