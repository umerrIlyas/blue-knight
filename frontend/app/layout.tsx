import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "BlueKnight — Agent Chat",
  description: "Persistent agent chat with search-criteria versioning",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
