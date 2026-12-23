"use client";

import { getDetail } from "@/lib/api";
import { formatMoney, formatTime } from "@/lib/format";
import { useResource } from "@/lib/use-resource";

import { Failure } from "./failure";
import { HistoryPlot } from "./history-plot";
import { Reasons, Verdict } from "./verdict";

export function TransactionView({ id }: { id: string }) {
  const { data: tx, error, retry } = useResource(id, (signal) => getDetail(id, signal));

  if (error) return <Failure message={error} retry={retry} />;
  if (!tx) return <p role="status">거래를 불러오는 중입니다.</p>;

  return (
    <article className="detail">
      <header>
        <div>
          <h2 className="figure">{formatMoney(tx.amount)}</h2>
          <p className="merchant">{tx.merchant}</p>
          <p className="note">
            {formatTime(tx.ts)}, {tx.category_name}, 카드 {tx.card_id}
          </p>
        </div>
        <Verdict result={tx} />
      </header>

      <Reasons reasons={tx.reasons} alert={tx.alert} />

      <section>
        <h3>이 카드의 직전 30일</h3>
        {tx.history.length === 0 ? (
          <p>직전 30일 동안 거래가 없습니다. 비교할 평소 금액이 없는 카드입니다.</p>
        ) : (
          <>
            <HistoryPlot current={tx} history={tx.history} />
            <details>
              <summary>거래 {tx.history.length}건을 표로 보기</summary>
              <div className="table">
                <table>
                  <thead>
                    <tr>
                      <th scope="col">시각</th>
                      <th scope="col">가맹점</th>
                      <th scope="col">업종</th>
                      <th scope="col">금액</th>
                    </tr>
                  </thead>
                  <tbody>
                    {tx.history.map((item) => (
                      <tr key={item.tx_id}>
                        <td>{formatTime(item.ts)}</td>
                        <td>{item.merchant}</td>
                        <td>{item.category_name}</td>
                        <td>{formatMoney(item.amount)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </details>
          </>
        )}
      </section>
    </article>
  );
}
