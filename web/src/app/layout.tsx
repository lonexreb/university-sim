import type { Metadata } from "next";
import { Geist, Geist_Mono, JetBrains_Mono } from "next/font/google";
import Link from "next/link";
import "./globals.css";

const geistSans = Geist({
  variable: "--font-geist-sans",
  subsets: ["latin"],
});

const geistMono = Geist_Mono({
  variable: "--font-geist-mono",
  subsets: ["latin"],
});

const jetbrainsMono = JetBrains_Mono({
  variable: "--font-jetbrains-mono",
  subsets: ["latin"],
});

export const metadata: Metadata = {
  title: "University Sim",
  description: "Multi-agent university simulation — Moltbook + Live Dashboard",
};

const NAV_LINKS = [
  { href: "/", label: "Home" },
  { href: "/campus", label: "Campus" },
  { href: "/moltbook", label: "Moltbook" },
  { href: "/agents", label: "Agents" },
  { href: "/dashboard", label: "Dashboard" },
  { href: "/history", label: "History" },
];

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body
        className={`${geistSans.variable} ${geistMono.variable} ${jetbrainsMono.variable} antialiased`}
      >
        {/* ---- HUD Navigation Bar ---- */}
        <nav className="glass-panel-flat sticky top-0 z-50 border-b border-[rgba(0,229,255,0.12)]"
          style={{
            boxShadow: "0 1px 30px rgba(0, 229, 255, 0.08), inset 0 -1px 0 rgba(0, 229, 255, 0.15)",
          }}
        >
          <div className="mx-auto max-w-7xl flex items-center justify-between px-6 py-3">
            {/* Logo */}
            <Link href="/" className="flex items-center gap-3 group">
              {/* Pulsing system-online dot */}
              <span
                className="animate-pulse-green inline-block h-2 w-2 rounded-full"
                style={{ backgroundColor: "#39ff14" }}
                aria-label="System online"
              />
              <span className="text-gradient text-lg font-bold tracking-tight">
                University Sim
              </span>
            </Link>

            {/* Nav links */}
            <div className="flex gap-7 text-sm font-medium">
              {NAV_LINKS.map((l) => (
                <Link
                  key={l.href}
                  href={l.href}
                  className="nav-link py-1"
                >
                  {l.label}
                </Link>
              ))}
            </div>
          </div>
        </nav>

        {/* ---- Main Content ---- */}
        <main className="mx-auto max-w-7xl px-6 py-8 animate-fade-in-up">
          {children}
        </main>
      </body>
    </html>
  );
}
