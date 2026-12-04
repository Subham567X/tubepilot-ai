import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "TubePilot AI — Your Channel. Your AI. Your Growth.",
  description:
    "Futuristic multilingual YouTube automation platform: Drive intelligence, FFmpeg Re-Edit Studio, Thumbnail/Logo/Banner Studios, Multilingual SEO, and authorized YouTube publishing.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="dark">
      <body className="min-h-screen antialiased selection:bg-cyan-400/30">{children}</body>
    </html>
  );
}
