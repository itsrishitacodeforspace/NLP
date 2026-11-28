/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  async rewrites() {
    // Proxy /api -> backend so the browser only ever talks to same-origin in
    // development. The backend URL comes from BACKEND_URL (default :8000,
    // matching FastAPI's API_PORT default).
    const backend = process.env.BACKEND_URL || 'http://127.0.0.1:8000';
    return [
      {
        source: '/api/:path*',
        destination: `${backend}/api/:path*`,
      },
    ];
  },
};

export default nextConfig;
