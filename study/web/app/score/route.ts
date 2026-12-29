export async function POST(request: Request) {
  const base = process.env.API_URL ?? "http://127.0.0.1:8000";
  try {
    const response = await fetch(`${base}/score`, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: await request.text(),
    });
    return Response.json(await response.json(), { status: response.status });
  } catch {
    return Response.json({ detail: "점수 서버가 꺼져 있어요" }, { status: 502 });
  }
}
