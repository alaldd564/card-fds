"use client";

import { type FormEvent, useState } from "react";

import { type Meta, postScore, type ScoreResult } from "@/lib/api";

import { Failure } from "./failure";
import { Reasons, Verdict } from "./verdict";

type State =
  | { step: "idle" }
  | { step: "busy" }
  | { step: "failed"; message: string }
  | { step: "done"; result: ScoreResult };

export function ScoreForm({ meta }: { meta: Meta }) {
  const [state, setState] = useState<State>({ step: "idle" });

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setState({ step: "busy" });
    try {
      const result = await postScore({
        card_id: String(form.get("card")),
        ts: String(form.get("ts")),
        amount: Number(form.get("amount")),
        category: String(form.get("category")),
      });
      setState({ step: "done", result });
    } catch (error) {
      setState({ step: "failed", message: (error as Error).message });
    }
  }

  return (
    <article className="detail">
      <h2 className="figure">거래 직접 입력</h2>
      <p className="lead">
        고른 카드의 지난 거래와 비교해서 확률을 계산합니다. 입력한 거래는 저장하지 않습니다.
      </p>
      {/* 값을 고치면 이전 결과가 새 값의 결과로 읽히지 않게 지운다 */}
      <form className="entry" onSubmit={submit} onChange={() => setState({ step: "idle" })}>
        <label>
          카드
          <select name="card">
            {meta.cards.map((card) => (
              <option key={card}>{card}</option>
            ))}
          </select>
        </label>
        <label>
          업종
          <select name="category" defaultValue="shopping_net">
            {Object.entries(meta.categories).map(([value, name]) => (
              <option key={value} value={value}>
                {name}
              </option>
            ))}
          </select>
        </label>
        <label>
          금액(달러)
          <input
            name="amount"
            type="number"
            inputMode="decimal"
            min="0.01"
            max="1000000"
            step="0.01"
            defaultValue="980.50"
            required
          />
        </label>
        <label>
          시각
          <input
            name="ts"
            type="datetime-local"
            min="2025-12-18T00:00"
            max="2025-12-31T23:59"
            defaultValue="2025-12-30T23:40"
            required
          />
        </label>
        <button type="submit" className="button primary" disabled={state.step === "busy"}>
          {state.step === "busy" ? "계산하는 중" : "확률 계산"}
        </button>
      </form>
      <div aria-live="polite">
        {state.step === "failed" && <Failure message={state.message} />}
        {state.step === "done" && (
          <>
            <Verdict result={state.result} />
            <Reasons reasons={state.result.reasons} alert={state.result.alert} />
          </>
        )}
      </div>
    </article>
  );
}
