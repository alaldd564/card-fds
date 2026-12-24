"use client";

import { useState } from "react";

import { getDetail, type HistoryItem } from "@/lib/api";
import { formatClock, formatDay, formatMoney, formatTime } from "@/lib/format";
import { useResource } from "@/lib/use-resource";

import { Failure } from "./failure";
import { MonthMap } from "./month-map";
import { Reasons, Verdict } from "./verdict";

const SHOWN = 6;

export function TransactionView({ id }: { id: string }) {
  const { data: tx, error, retry } = useResource(id, (signal) => getDetail(id, signal));

  if (error) return <Failure message={error} retry={retry} />;
  if (!tx) return <p role="status">거래를 불러오는 중입니다.</p>;

  return (
    <article>
      <header className="facts">
        <div>
          <h2>{formatMoney(tx.amount)}</h2>
          <p className="merchant">{tx.merchant}</p>
          <p className="note">
            {formatTime(tx.ts)}, {tx.category_name}, 카드 {tx.card_id}
          </p>
        </div>
        <Verdict result={tx} />
      </header>
      <MonthMap current={tx} history={tx.history} />
      <div className="columns">
        <Reasons reasons={tx.reasons} alert={tx.alert} />
        <History items={tx.history} />
      </div>
    </article>
  );
}

function History({ items }: { items: HistoryItem[] }) {
  const [all, setAll] = useState(false);
  return (
    <section>
      <h3>바로 앞 거래</h3>
      {items.length === 0 ? (
        <p>직전 30일 동안 거래가 없습니다. 평소와 비교할 수 없는 카드입니다.</p>
      ) : (
        <>
          <table>
            <thead className="hidden">
              <tr>
                <th scope="col">날짜</th>
                <th scope="col">시각</th>
                <th scope="col">가맹점과 업종</th>
                <th scope="col">금액</th>
              </tr>
            </thead>
            <tbody>
              {(all ? items : items.slice(0, SHOWN)).map((item) => (
                <tr key={item.tx_id} className={item.alert ? "alert" : undefined}>
                  <td>{formatDay(item.ts)}</td>
                  <td>{formatClock(item.ts)}</td>
                  <td>
                    {item.merchant} <span className="note">{item.category_name}</span>
                  </td>
                  <td>
                    {item.alert && <span className="hidden">경보, </span>}
                    <span className="sum">{formatMoney(item.amount)}</span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          {items.some((item) => item.alert) && (
            <p className="note">
              노란 금액은 그때도 경보가 울린 거래입니다. 12월 18일 전의 거래는 심사 대상이 아니라서
              표시하지 않습니다.
            </p>
          )}
          {items.length > SHOWN && (
            <button type="button" className="link" onClick={() => setAll(!all)}>
              {all ? "접기" : `30일 치 ${items.length}건 모두 보기`}
            </button>
          )}
        </>
      )}
    </section>
  );
}
