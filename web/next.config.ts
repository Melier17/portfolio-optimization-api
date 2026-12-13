import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  poweredByHeader: false,
  reactStrictMode: true,
  // PDF.js loads its worker at runtime. Keep the package external on the
  // Node.js server so Next.js does not bundle a broken worker chunk.
  serverExternalPackages: ["pdfjs-dist"],
};

export default nextConfig;
