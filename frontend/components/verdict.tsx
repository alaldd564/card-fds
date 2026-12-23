import type { Reason, ScoreResult } from "@/lib/api";
import { formatRisk, logitPosition } from "@/lib/format";

const TICKS = [0.001, 0.1, 0.5, 0.9, 0.999];

export function Verdict({ result }: { result: Omit<ScoreResult, "reasons"> }) {
  const threshold = logitPosition(result.threshold);
  return (
    <section className="verdict" aria-label="판정">
      <p>
        <strong className={result.alert ? "marked" : undefined}>
          {result.alert ? "경보" : "통과"}
        </strong>{" "}
        사기일 확률 {formatRisk(result.score)}
      </p>
      <div className="scale" aria-hidden="true">
        {result.alert && (
          <span
            className="over"
            style={{ left: `${threshold}%`, right: `${100 - logitPosition(result.score)}%` }}
          />
        )}
        {TICKS.map((tick) => (
          <span key={tick} className="tick" style={{ left: `${logitPosition(tick)}%` }}>
            {tick * 100}%
          </span>
        ))}
        <span className="limit" style={{ left: `${threshold}%` }}>
          기준 {formatRisk(result.threshold)}
        </span>
        <span className="needle" style={{ left: `${logitPosition(result.score)}%` }} />
      </div>
      <p className="hidden">경보 기준은 {formatRisk(result.threshold)}입니다.</p>
    </section>
  );
}

export function Reasons({ reasons, alert }: { reasons: Reason[]; alert: boolean }) {
  const longest = Math.max(...reasons.map((reason) => reason.contribution));
  return (
    <section>
      <h3>{alert ? "의심 사유" : "확률을 올린 항목"}</h3>
      {reasons.length === 0 ? (
        <p>확률을 올린 항목이 없습니다.</p>
      ) : (
        <>
          <ol className={alert ? "reasons alert" : "reasons"}>
            {reasons.map((reason) => (
              <li
                key={reason.feature}
                style={{ backgroundSize: `${(reason.contribution / longest) * 100}% 100%` }}
              >
                {reason.text}
              </li>
            ))}
          </ol>
          <p className="note">
            길게 칠한 항목일수록 모델이 확률을 더 올렸습니다. 사기의 원인이라는 뜻은 아닙니다.
          </p>
        </>
      )}
    </section>
  );
}
