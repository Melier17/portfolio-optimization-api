import { NextRequest, NextResponse } from "next/server";

const API_URL = (process.env.PORTFOLIO_API_URL || "https://portfolio-optimization-api-gij7.onrender.com").replace(/\/$/, "");

type Context = { params: Promise<{ action: string }> };

async function forward(request: NextRequest, context: Context) {
  const { action } = await context.params;
  if (request.method === "POST") {
    const origin = request.headers.get("origin");
    if (!origin || origin !== request.nextUrl.origin) {
      return NextResponse.json({ detail: "Cross-origin request rejected." }, { status: 403 });
    }
  }
  if (!["register", "login", "me", "logout", "history"].includes(action)) {
    return NextResponse.json({ detail: "Not found." }, { status: 404 });
  }
  const headers = new Headers();
  const cookie = request.headers.get("cookie");
  if (cookie) headers.set("cookie", cookie);
  const origin = request.headers.get("origin");
  if (origin) headers.set("origin", origin);
  const contentType = request.headers.get("content-type");
  if (contentType) headers.set("content-type", contentType);
  const init: RequestInit = { method: request.method, headers, cache: "no-store" };
  if (request.method !== "GET" && request.method !== "HEAD") init.body = await request.text();

  try {
    const upstream = await fetch(`${API_URL}/api/v1/auth/${action}`, init);
    const responseHeaders = new Headers();
    const upstreamType = upstream.headers.get("content-type");
    if (upstreamType) responseHeaders.set("content-type", upstreamType);
    const setCookie = upstream.headers.get("set-cookie");
    if (setCookie) responseHeaders.set("set-cookie", setCookie);
    return new NextResponse(upstream.status === 204 ? null : await upstream.text(), {
      status: upstream.status,
      headers: responseHeaders,
    });
  } catch {
    return NextResponse.json({ detail: "Account service is temporarily unavailable." }, { status: 503 });
  }
}

export const GET = forward;
export const POST = forward;
