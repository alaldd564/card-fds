import { useCallback, useEffect, useState } from "react";

type Settled<T> = { key: string; data?: T; error?: string };

/** key가 바뀌면 다시 불러온다. 늦게 도착한 이전 응답은 버린다. */
export function useResource<T>(key: string, load: (signal: AbortSignal) => Promise<T>) {
  const [attempt, setAttempt] = useState(0);
  const [settled, setSettled] = useState<Settled<T> | null>(null);
  const requestKey = `${key}#${attempt}`;

  useEffect(() => {
    const controller = new AbortController();
    load(controller.signal).then(
      (data) => {
        if (!controller.signal.aborted) setSettled({ key: requestKey, data });
      },
      (error: Error) => {
        if (!controller.signal.aborted) setSettled({ key: requestKey, error: error.message });
      },
    );
    return () => controller.abort();
    // load는 key로 정해지므로 key만 지켜본다
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [requestKey]);

  const current = settled?.key === requestKey ? settled : null;
  const retry = useCallback(() => setAttempt((n) => n + 1), []);
  return { data: current?.data, error: current?.error, loading: current === null, retry };
}
