/**
 * The browser calls the API under `/api/*`; Next proxies that to the FastAPI
 * backend server-side, so there are no cross-origin requests from the browser.
 * Point BACKEND_URL elsewhere if your API isn't on :8000.
 */
const backend = process.env.BACKEND_URL || "http://localhost:8000";

/** @type {import('next').NextConfig} */
const nextConfig = {
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${backend}/:path*` }];
  },
};

export default nextConfig;
