import { NextResponse } from "next/server";

export const runtime = "nodejs";

const API_URL = (
  process.env.PORTFOLIO_API_URL ||
  process.env.NEXT_PUBLIC_API_URL ||
  "https://portfolio-optimization-api-gij7.onrender.com"
).replace(/\/$/, "");

export async function POST(request: Request) {
  try {
    const formData = await request.formData();
    const headers = new Headers();
    const cookie = request.headers.get("cookie");
    if (cookie) headers.set("cookie", cookie);
    const upstream = await fetch(`${API_URL}/optimize-portfolio`, {
      method: "POST",
      headers,
      body: formData,
      cache: "no-store",
    });

    const payload = await upstream.arrayBuffer();
    return new Response(payload, {
      status: upstream.status,
      headers: {
        "Content-Type": upstream.headers.get("content-type") || "application/json",
        "Cache-Control": "no-store",
      },
    });
  } catch {
    return NextResponse.json(
      { detail: "The optimization service is temporarily unavailable. Please try again." },
      { status: 502 },
    );
  }
}
