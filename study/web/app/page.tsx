"use client";

import { useState, type FormEvent } from "react";

type Result = { score: number; alert: boolean; reasons: string[] };

export default function Page() {
  const [result, setResult] = useState<Result | null>(null);
  const [error, setError] = useState("");

  async function send(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setResult(null);
    setError("");
    try {
      const response = await fetch("/score", {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({
          card_id: form.get("card_id"),
          ts: form.get("ts"),
          amount: Number(form.get("amount")),
          category: form.get("category"),
        }),
      });
      const data = await response.json();
      if (response.ok) setResult(data);
      else setError(typeof data.detail === "string" ? data.detail : "입력한 값을 확인해 주세요");
    } catch {
      setError("서버에 연결할 수 없어요");
    }
  }

  return (
    <main style={{ maxWidth: 480, margin: "40px auto", padding: 16 }}>
      <h1>이 거래를 막을까요?</h1>
      <form onSubmit={send} style={{ display: "grid", gap: 12, margin: "24px 0" }}>
        <label>카드 <input name="card_id" defaultValue="C0005" required /></label>
        <label>시각 <input name="ts" type="datetime-local" defaultValue="2025-12-30T23:40" required /></label>
        <label>금액 <input name="amount" type="number" step="0.01" min="0.01" defaultValue="980.5" required /></label>
        <label>업종 <select name="category">
          <option value="shopping_net">온라인 쇼핑</option>
          <option value="grocery_pos">마트</option>
          <option value="gas_transport">주유, 교통</option>
        </select></label>
        <button>확인하기</button>
      </form>
      {error && <p role="alert">{error}</p>}
      {result && (
        <section aria-live="polite">
          <h2>{result.alert ? "확인이 필요한 거래예요" : "그대로 통과해도 돼요"}</h2>
          <p>사기 확률 {(result.score * 100).toFixed(1)}%</p>
          <ul>{result.reasons.map((reason) => <li key={reason}>{reason}</li>)}</ul>
        </section>
      )}
    </main>
  );
}
