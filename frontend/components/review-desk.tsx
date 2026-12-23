"use client";

import { useSearchParams } from "next/navigation";
import { useEffect, useRef } from "react";

import { getMeta } from "@/lib/api";
import { useResource } from "@/lib/use-resource";

import { Failure } from "./failure";
import { Guide } from "./guide";
import { Queue } from "./queue";
import { ScoreForm } from "./score-form";
import { TransactionView } from "./transaction-view";

const NEW = "new";

export function ReviewDesk() {
  const meta = useResource("meta", getMeta);
  const selected = useSearchParams().get("tx");
  const pane = useRef<HTMLElement>(null);

  const listTop = useRef(0);

  // 휴대폰에서는 목록과 상세가 같은 스크롤을 쓴다. 상세는 맨 위에서 열고, 돌아오면 보던 자리로 간다
  useEffect(() => {
    pane.current?.scrollTo({ top: 0 });
    if (window.matchMedia("(min-width: 900px)").matches) return;
    window.scrollTo({ top: selected ? 0 : listTop.current });
    if (selected) pane.current?.focus({ preventScroll: true });
  }, [selected]);

  // 주소에 남겨 두면 뒤로 가기와 링크 공유가 그대로 동작한다
  function open(id: string | null, replace = false) {
    if (selected === null) listTop.current = window.scrollY;
    const url = id ? `?tx=${id}` : window.location.pathname;
    if (replace) window.history.replaceState(null, "", url);
    else window.history.pushState(null, "", url);
  }

  if (meta.error) {
    return (
      <main className="whole">
        <h1>이상거래 심사</h1>
        <Failure message={meta.error} retry={meta.retry} />
      </main>
    );
  }
  if (!meta.data) {
    return (
      <main className="whole">
        <h1>이상거래 심사</h1>
        <p role="status">거래를 불러오는 중입니다.</p>
      </main>
    );
  }

  return (
    <div className="desk" data-open={selected !== null}>
      <header className="masthead">
        <h1>이상거래 심사</h1>
        <p>합성 데이터입니다. 사기 카드를 실제보다 많이 넣었습니다.</p>
        <button type="button" className="button" onClick={() => open(NEW)}>
          거래 직접 입력
        </button>
      </header>

      <Queue meta={meta.data} selected={selected} onOpen={open} />

      <main className="sheet" ref={pane} tabIndex={-1}>
        {selected !== null && (
          <button type="button" className="link back" onClick={() => open(null)}>
            목록으로
          </button>
        )}
        {selected === null && <Guide meta={meta.data} />}
        {selected === NEW && <ScoreForm meta={meta.data} />}
        {selected !== null && selected !== NEW && <TransactionView key={selected} id={selected} />}
      </main>
    </div>
  );
}
