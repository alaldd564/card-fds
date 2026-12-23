"use client";

import { type PointerEvent, useState } from "react";

import type { HistoryItem, Transaction } from "@/lib/api";
import { formatMoney, formatTime, quantile, toMillis } from "@/lib/format";

const DAYS = 30;
const DAY = 86_400_000;
// 거래가 이보다 적으면 "평소 금액" 띠가 우연에 좌우된다
const ENOUGH = 10;

type Props = { current: Transaction; history: HistoryItem[] };

export function HistoryPlot({ current, history }: Props) {
  const [active, setActive] = useState<HistoryItem | null>(null);

  const end = toMillis(current.ts);
  const amounts = history.map((item) => item.amount);
  const low = Math.floor(Math.log10(Math.min(current.amount, ...amounts)));
  const high = Math.max(low + 1, Math.log10(Math.max(current.amount, ...amounts)) + 0.15);
  const x = (ts: string) => (1 - (end - toMillis(ts)) / (DAYS * DAY)) * 100;
  const y = (amount: number) => ((high - Math.log10(amount)) / (high - low)) * 100;

  const ticks = Array.from({ length: Math.floor(high) - low + 1 }, (_, i) => 10 ** (low + i));
  const usual =
    history.length >= ENOUGH ? [quantile(amounts, 0.1), quantile(amounts, 0.9)] : null;
  const summary = usual
    ? `평소 금액은 ${formatMoney(usual[0])}에서 ${formatMoney(usual[1])} 사이이고 이번 거래는 ${formatMoney(current.amount)}입니다.`
    : `거래가 ${history.length}건뿐이라 평소 금액을 정하기 어렵습니다. 이번 거래는 ${formatMoney(current.amount)}입니다.`;

  function track(event: PointerEvent<HTMLDivElement>) {
    const box = event.currentTarget.getBoundingClientRect();
    let nearest: HistoryItem | null = null;
    let best = 28;
    for (const item of history) {
      const distance = Math.hypot(
        box.left + (x(item.ts) / 100) * box.width - event.clientX,
        box.top + (y(item.amount) / 100) * box.height - event.clientY,
      );
      if (distance < best) [nearest, best] = [item, distance];
    }
    setActive(nearest);
  }

  return (
    <figure className="plot">
      <figcaption>{summary}</figcaption>
      <div className="frame">
        <div
          className="field"
          aria-hidden="true"
          onPointerMove={track}
          onPointerDown={track}
          onPointerLeave={() => setActive(null)}
        >
          {ticks.map((tick) => (
            <span key={tick} className="tick" style={{ top: `${y(tick)}%` }}>
              <span>${tick.toLocaleString("en-US")}</span>
            </span>
          ))}
          {usual && (
            <span
              className="usual"
              style={{ top: `${y(usual[1])}%`, height: `${y(usual[0]) - y(usual[1])}%` }}
            />
          )}
          {history.map((item) => (
            <span
              key={item.tx_id}
              className={item === active ? "dot active" : "dot"}
              style={{ left: `${x(item.ts)}%`, top: `${y(item.amount)}%` }}
            />
          ))}
          <span
            className={current.alert ? "dot now alert" : "dot now"}
            style={{ left: "100%", top: `${y(current.amount)}%` }}
          />
          {active && (
            <span
              className="tip"
              data-side={x(active.ts) > 50 ? "left" : "right"}
              style={{ left: `${x(active.ts)}%`, top: `${y(active.amount)}%` }}
            >
              <strong>{formatMoney(active.amount)}</strong>
              {active.merchant}
              <br />
              {formatTime(active.ts)}, {active.category_name}
            </span>
          )}
        </div>
        <div className="span" aria-hidden="true">
          <span>30일 전</span>
          <span>이번 거래</span>
        </div>
      </div>
      <ul className="legend">
        <li>
          <span className={current.alert ? "dot now alert" : "dot now"} /> 이번 거래
        </li>
        <li>
          <span className="dot" /> 지난 거래
        </li>
        {usual && (
          <li>
            <span className="usual" /> 지난 거래 열 건 중 여덟 건이 든 범위
          </li>
        )}
      </ul>
      <p className="note">세로 눈금은 한 칸마다 10배씩 커집니다.</p>
    </figure>
  );
}
