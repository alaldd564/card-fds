import type { Reason, ScoreResult } from "@/lib/api";
import { formatRisk } from "@/lib/format";

export function Verdict({ result }: { result: Omit<ScoreResult, "reasons"> }) {
  return (
    <div className="verdict">
      <span className={result.alert ? "seal alert" : "seal"}>{result.alert ? "경보" : "통과"}</span>
      <p>
        <strong>사기일 확률 {formatRisk(result.score)}</strong>
        <span>
          기준 {formatRisk(result.threshold)}를 {result.alert ? "넘었습니다" : "넘지 않았습니다"}
        </span>
      </p>
    </div>
  );
}

export function Reasons({ reasons, alert }: { reasons: Reason[]; alert: boolean }) {
  const longest = Math.max(...reasons.map((reason) => reason.contribution));
  return (
    <section>
      <h3>{alert ? "의심 사유" : "그래도 위험을 높인 항목"}</h3>
      {reasons.length === 0 ? (
        <p>위험을 높인 항목이 없습니다.</p>
      ) : (
        <>
          <ol className="reasons">
            {reasons.map((reason) => (
              <li key={reason.feature}>
                <span>{reason.text}</span>
                <span className="bar" aria-hidden="true">
                  <span style={{ width: `${(reason.contribution / longest) * 100}%` }} />
                </span>
              </li>
            ))}
          </ol>
          <p className="note">
            막대가 길수록 모델이 확률을 더 높게 본 항목입니다. 사기의 원인이라는 뜻은 아닙니다.
          </p>
        </>
      )}
    </section>
  );
}
