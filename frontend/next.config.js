/** @type {import('next').NextConfig} */
const nextConfig = {
  async rewrites() {
    return [
      {
        source: "/api/auth/:path*",
        destination: "http://auth:8000/api/auth/:path*",
      },
      {
        source: "/api/:path*",
        destination: "http://api:8001/api/:path*",
      },
    ];
  },
};

module.exports = nextConfig;
