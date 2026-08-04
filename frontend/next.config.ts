import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // API 代理 - 将 /api/* 转发到 FastAPI 后端
  async rewrites() {
    return [
      {
        source: "/api/:path*",
        destination: "http://localhost:8000/api/:path*",
      },
    ];
  },
};

export default nextConfig;
