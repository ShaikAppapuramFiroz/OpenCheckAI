/** @type {import('next').NextConfig} */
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
}

export default nextConfig
