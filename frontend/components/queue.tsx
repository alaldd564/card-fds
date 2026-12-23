"use client";

import { type KeyboardEvent, useState } from "react";

import { getTransactions, type Meta, type Transaction } from "@/lib/api";
import { formatClock, formatDay, formatMoney, formatRisk, logitPosition } from "@/lib/format";
import { useResource } from "@/lib/use-resource";

import { Failure } from "./failure";

const PAGE = 50;

type Filters = { alertsOnly: boolean; sort: "recent" | "score"; card: string };

type Props = {
  meta: Meta;
  selected: string | null;
  onOpen: (id: string, replace?: boolean) => void;
};

export function Queue({ meta, selected, onOpen }: Props) {
  const [filters, setFilters] = useState<Filters>({ alertsOnly: true, sort: "recent", card: "" });
  const change = (next: Partial<Filters>) => setFilters((now) => ({ ...now, ...next }));

  return (
    <section className="queue" aria-label="거래 목록">
      <div className="filters">
        <fieldset className="switch">
          <legend className="hidden">보여줄 거래</legend>
          <label>
            <input
              type="radio"
              name="scope"
              checked={filters.alertsOnly}
              onChange={() => change({ alertsOnly: true })}
            />
            <span>경보 {meta.alerts.toLocaleString("ko-KR")}</span>
          </label>
          <label>
            <input
              type="radio"
              name="scope"
              checked={!filters.alertsOnly}
              onChange={() => change({ alertsOnly: false })}
            />
            <span>전체 {meta.total.toLocaleString("ko-KR")}</span>
          </label>
        </fieldset>
        <select
          aria-label="정렬"
          value={filters.sort}
          onChange={(event) => change({ sort: event.target.value as Filters["sort"] })}
        >
          <option value="recent">최근 거래부터</option>
          <option value="score">확률 높은 순</option>
        </select>
        <select
          aria-label="카드"
          value={filters.card}
          onChange={(event) => change({ card: event.target.value })}
        >
          <option value="">모든 카드</option>
          {meta.cards.map((card) => (
            <option key={card}>{card}</option>
          ))}
        </select>
      </div>
      <Rows key={JSON.stringify(filters)} filters={filters} selected={selected} onOpen={onOpen} />
    </section>
  );
}

function Rows({ filters, selected, onOpen }: { filters: Filters } & Omit<Props, "meta">) {
  const query = (offset: number) => {
    const params = new URLSearchParams({
      sort: filters.sort,
      limit: String(PAGE),
      offset: String(offset),
    });
    if (filters.alertsOnly) params.set("alert", "true");
    if (filters.card) params.set("card_id", filters.card);
    return params;
  };
  const first = useResource("first", (signal) => getTransactions(query(0), signal));
  const [more, setMore] = useState<Transaction[]>([]);
  const [pending, setPending] = useState(false);
  const [moreError, setMoreError] = useState<string>();

  if (first.error) return <Failure message={first.error} retry={first.retry} />;
  if (!first.data) return <RowsSkeleton />;

  const items = [...first.data.items, ...more];
  const { total } = first.data;
  if (total === 0) {
    return (
      <p className="empty">
        {filters.alertsOnly
          ? "이 조건에 맞는 경보가 없습니다. 전체를 누르면 나머지 거래를 볼 수 있습니다."
          : "이 조건에 맞는 거래가 없습니다."}
      </p>
    );
  }

  async function loadMore() {
    setPending(true);
    setMoreError(undefined);
    try {
      const page = await getTransactions(query(items.length), AbortSignal.timeout(15_000));
      setMore((now) => [...now, ...page.items]);
    } catch (error) {
      setMoreError((error as Error).message);
    } finally {
      setPending(false);
    }
  }

  function move(event: KeyboardEvent<HTMLOListElement>) {
    const step = { ArrowDown: 1, ArrowUp: -1 }[event.key];
    if (!step) return;
    const buttons = [...event.currentTarget.querySelectorAll<HTMLButtonElement>("button")];
    const next = buttons[buttons.indexOf(event.target as HTMLButtonElement) + step];
    if (!next) return;
    event.preventDefault();
    next.focus();
    // 넓은 화면에서는 옮기는 즉시 오른쪽에 보여준다. 방문 기록은 쌓지 않는다
    if (window.matchMedia("(min-width: 900px)").matches) onOpen(next.value, true);
  }

  return (
    <div className="scroll">
      <ol className="rows" onKeyDown={move}>
        {items.map((tx) => (
          <li key={tx.tx_id}>
            <button
              type="button"
              className="row"
              value={tx.tx_id}
              aria-current={tx.tx_id === selected ? "true" : undefined}
              onClick={() => onOpen(tx.tx_id)}
            >
              <span className="day">{formatDay(tx.ts)}</span>
              <span className="clock">{formatClock(tx.ts)}</span>
              <span className="where">
                {tx.merchant} <span className="note">{tx.category_name}</span>
              </span>
              <span className="amount">{formatMoney(tx.amount)}</span>
              <span
                className={tx.alert ? "risk alert" : "risk"}
                style={{ backgroundSize: `${logitPosition(tx.score)}% 100%` }}
              >
                {tx.alert && <span className="hidden">경보, </span>}
                {formatRisk(tx.score)}
              </span>
            </button>
          </li>
        ))}
      </ol>
      {moreError && <Failure message={moreError} />}
      {items.length < total && (
        <button type="button" className="button more" onClick={loadMore} disabled={pending}>
          {pending ? "불러오는 중" : `${Math.min(PAGE, total - items.length)}건 더 보기`}
        </button>
      )}
    </div>
  );
}

function RowsSkeleton() {
  return (
    <div className="scroll" role="status">
      <span className="hidden">거래를 불러오는 중입니다.</span>
      {Array.from({ length: 16 }, (_, i) => (
        <div key={i} className="row ghost" aria-hidden="true" />
      ))}
    </div>
  );
}
