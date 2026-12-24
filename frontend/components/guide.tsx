import type { Meta } from "@/lib/api";
import { formatRisk } from "@/lib/format";

const count = (value: number) => value.toLocaleString("ko-KR");
const month = (date: string) => `${Number(date.slice(5, 7))}월`;

/** 거래를 고르기 전에 경보 기준과 그 성적을 알려 준다. 담당자가 경보를 얼마나 믿을지 정하는 근거다. */
export function Guide({ meta }: { meta: Meta }) {
  const { validation, threshold, missed_fraud_cost: missed, false_alarm_cost: falseAlarm } = meta;
  const { frauds, caught, alerts } = validation;
  return (
    <section className="blank">
      <h2>왼쪽에서 거래를 고르세요</h2>
      <p>
        사기일 확률이 {formatRisk(threshold)}를 넘으면 경보가 울립니다. 사기를 놓친 손실(
        {count(missed)}원)을 오경보를 확인하는 비용({count(falseAlarm)}원)의{" "}
        {Math.round(missed / falseAlarm)}배로 가정해서 기준이 낮습니다.
      </p>
      <div className="record">
        <Share label={`사기 ${count(frauds)}건 중 ${count(caught)}건을 잡았습니다`} part={caught / frauds} />
        <Share label={`경보 ${count(alerts)}건 중 ${count(caught)}건이 사기였습니다`} part={caught / alerts} />
        <p className="note">
          이 기준을 정한 검증 기간({month(validation.start)}~{month(validation.end)})의 결과입니다.
          경보의 {Math.round((1 - caught / alerts) * 100)}%는 정상 거래였으니 사유와 지난 거래를 함께 확인하세요.
        </p>
      </div>
      <p>목록에서 위아래 방향키로 거래를 옮겨 다닐 수 있습니다.</p>
    </section>
  );
}

function Share({ label, part }: { label: string; part: number }) {
  return (
    <div>
      <p>{label}</p>
      <div className="bar" aria-hidden="true">
        <span style={{ flex: part }} />
        <span style={{ flex: 1 - part }} />
      </div>
    </div>
  );
}
