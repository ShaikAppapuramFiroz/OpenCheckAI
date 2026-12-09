/**
 * Next.js proxy to the FastAPI backend.
 *
 * The browser only ever talks to the Next.js origin.  This route forwards
 * every request to the Python API, attaching the bearer token from the
 * incoming request.  That keeps the app working inside the sandbox preview
 * iframe (which is cross-origin) and avoids CORS issues entirely.
 */

import { NextRequest } from "next/server";

const BACKEND_URL =
  process.env.OPENCHECKAI_BACKEND_URL ??
  process.env.NEXT_PUBLIC_API_URL ??
  "http://127.0.0.1:8000";

export const dynamic = "force-dynamic";
export const runtime = "nodejs";

async function proxy(request: NextRequest, path: string[]) {
  const search = request.nextUrl.search;
  const target = `${BACKEND_URL}/${path.join("/")}${search}`;

  const headers = new Headers();
  const auth = request.headers.get("authorization");
  if (auth) headers.set("authorization", auth);

  const contentType = request.headers.get("content-type");
  const isMultipart = contentType?.includes("multipart/form-data");

  let body: BodyInit | undefined;
  if (!["GET", "HEAD"].includes(request.method)) {
    if (isMultipart) {
      // Forward the multipart body verbatim.
      body = await request.arrayBuffer();
      headers.set("content-type", contentType as string);
    } else {
      const raw = await request.text();
      if (raw) {
        body = raw;
        if (contentType) headers.set("content-type", contentType);
      }
    }
  }

  try {
    const response = await fetch(target, {
      method: request.method,
      headers,
      body,
      // Never cache - results are user specific.
      cache: "no-store",
    });

    const responseHeaders = new Headers();
    const responseType = response.headers.get("content-type");
    if (responseType) responseHeaders.set("content-type", responseType);
    const disposition = response.headers.get("content-disposition");
    if (disposition) responseHeaders.set("content-disposition", disposition);

    const payload = responseType?.includes("application/json")
      ? JSON.stringify(await response.json())
      : await response.arrayBuffer();

    return new Response(payload, {
      status: response.status,
      headers: responseHeaders,
    });
  } catch (error) {
    console.error(`[proxy] ${request.method} ${target} failed:`, error);
    return Response.json(
      {
        detail:
          "The OpenCheckAI analysis service is unreachable. " +
          "Start it with `python3 scripts/start_backend.py`.",
      },
      { status: 503 },
    );
  }
}

type RouteContext = { params: Promise<{ path: string[] }> };

export async function GET(request: NextRequest, context: RouteContext) {
  const { path } = await context.params;
  return proxy(request, path);
}

export async function POST(request: NextRequest, context: RouteContext) {
  const { path } = await context.params;
  return proxy(request, path);
}

export async function PUT(request: NextRequest, context: RouteContext) {
  const { path } = await context.params;
  return proxy(request, path);
}

export async function PATCH(request: NextRequest, context: RouteContext) {
  const { path } = await context.params;
  return proxy(request, path);
}

export async function DELETE(request: NextRequest, context: RouteContext) {
  const { path } = await context.params;
  return proxy(request, path);
}
