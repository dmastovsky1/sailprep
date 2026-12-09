import type { NextConfig } from "next";

// The browser calls /api/v1/* on the web app's own origin and src/app/api/v1/[...path]
// forwards it to SAILPREP_API_URL at runtime, which keeps CORS out of the browser.
const nextConfig: NextConfig = {
  output: "standalone",
  // react-pdf renders on the server; keep it out of the bundler.
  serverExternalPackages: ["@react-pdf/renderer"],
  // pdfkit loads its built-in font metrics with a computed require, which file tracing
  // misses; without them the standalone server (Docker) cannot render PDFs.
  outputFileTracingIncludes: {
    "/brief/pdf": [
      "./node_modules/pdfkit/js/standard-fonts/**",
      "./node_modules/pdfkit/js/data/**",
    ],
  },
};

export default nextConfig;
