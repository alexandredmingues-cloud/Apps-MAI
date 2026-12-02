import path from "node:path";
import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  reactStrictMode: true,
  poweredByHeader: false,
  // Le frontend vit dans un monorepo avec un package-lock racine indépendant
  // (tests Firestore). Fixer explicitement la racine évite une détection ambiguë
  // et garantit que le tracing de production inclut les dépendances du frontend.
  outputFileTracingRoot: path.resolve(__dirname, "../.."),
};

export default nextConfig;
