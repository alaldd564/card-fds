import type { NextRequest } from "next/server";

// 브라우저는 이 서버만 부르고, API 주소는 실행할 때 환경변수로 정한다
const ALLOWED = new Set(["meta", "transactions", "score"]);

async function forward(request: NextRequest, context: { params: Promise<{ path: string[] }> }) {
  const { path } = await context.params;
  if (!ALLOWED.has(path[0])) {
    return Response.json({ detail: "없는 주소입니다" }, { status: 404 });
  }
  const base = process.env.API_URL ?? "http://127.0.0.1:8000";
  const target = `${base}/${path.map(encodeURIComponent).join("/")}${request.nextUrl.search}`;
  try {
    const response = await fetch(target, {
      method: request.method,
      headers: { "content-type": "application/json" },
      body: request.method === "POST" ? await request.text() : undefined,
      cache: "no-store",
      signal: AbortSignal.timeout(10_000),
    });
    return new Response(response.body, {
      status: response.status,
      headers: { "content-type": response.headers.get("content-type") ?? "application/json" },
    });
  } catch {
    return Response.json({ detail: "점수 API에 연결할 수 없습니다" }, { status: 502 });
  }
}

export { forward as GET, forward as POST };
