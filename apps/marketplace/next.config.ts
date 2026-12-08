import type { NextConfig } from "next";

// The browser calls /api/... on this origin; Next forwards it to the API gateway.
const gateway = process.env.GATEWAY_URL ?? "http://localhost:8080";

const config: NextConfig = {
  output: "standalone",
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${gateway}/api/:path*` }];
  },
};

export default config;
