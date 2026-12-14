/** @type {import('next').NextConfig} */

// Security headers applied to every response.
//
// The app talks to its own FastAPI backend through the `/api/backend/*`
// proxy, so the CSP only has to allow same-origin resources.  The only
// external origin is the sandbox preview host, which serves the page
// itself, so `connect-src` stays on self.
const securityHeaders = [
  { key: "X-Content-Type-Options", value: "nosniff" },
  { key: "X-Frame-Options", value: "DENY" },
  { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
  {
    key: "Permissions-Policy",
    value: "camera=(), microphone=(), geolocation=(), interest-cohort=()",
  },
  {
    key: "Content-Security-Policy",
    value: [
      "default-src 'self'",
      // `unsafe-inline` is required by Tailwind's inline styles and the
      // theme provider; `unsafe-eval` is needed by the React dev runtime.
      "script-src 'self' 'unsafe-inline' 'unsafe-eval'",
      "style-src 'self' 'unsafe-inline'",
      "img-src 'self' data: blob:",
      "font-src 'self' data:",
      "connect-src 'self'",
      "form-action 'self'",
      "frame-ancestors 'none'",
      "base-uri 'self'",
      "object-src 'none'",
    ].join("; "),
  },
];

const nextConfig = {
  typescript: {
    ignoreBuildErrors: true,
  },
  images: {
    unoptimized: true,
  },
  allowedDevOrigins: [
    "e2b.app",
    "agent37.app",
    "on.boat.dev",
    "*.e2b.app",
    "*.agent37.app",
    "*.on.boat.dev",
  ],
  async headers() {
    return [
      {
        source: "/:path*",
        headers: securityHeaders,
      },
    ];
  },
}

export default nextConfig
