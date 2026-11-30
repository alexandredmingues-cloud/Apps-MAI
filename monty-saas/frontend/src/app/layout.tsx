import type { Metadata } from "next";
import { Playfair_Display, Plus_Jakarta_Sans } from "next/font/google";
import "./globals.css";

const displayFont = Playfair_Display({
  subsets: ["latin"],
  weight: ["600", "700"],
  display: "swap",
  variable: "--font-playfair",
});

const sansFont = Plus_Jakarta_Sans({
  subsets: ["latin"],
  weight: ["400", "500", "600", "700"],
  display: "swap",
  variable: "--font-jakarta",
});

export const metadata: Metadata = {
  title: "Monty SaaS — Système d'exploitation immobilier multi-agences",
  description:
    "L'humain avant tout. La technologie au service du conseiller immobilier.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="fr" className={`${displayFont.variable} ${sansFont.variable}`}>
      <head>
        <link rel="manifest" href="/manifest.webmanifest" />
        <link rel="icon" href="/icon-monty.svg" type="image/svg+xml" />
        <meta name="theme-color" content="#0B3B2E" />
      </head>
      <body className="font-sans antialiased bg-ivoryWarm text-obsidianInk">
        {children}
      </body>
    </html>
  );
}
