import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Aureon | Portfolio Intelligence",
  description: "Modern portfolio optimization and risk analytics powered by quantitative methods.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="es">
      <body>{children}</body>
    </html>
  );
}
