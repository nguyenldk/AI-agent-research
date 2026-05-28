import type { Metadata } from "next";
import { DisclaimerFooter } from "@/components/DisclaimerFooter";
import { SiteHeader } from "@/components/SiteHeader";
import "./globals.css";

export const metadata: Metadata = {
  title: "Fasting Drink Research Dashboard",
  description: "Mock-mode multi-agent ingredient research dashboard",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <SiteHeader />
        <main>{children}</main>
        <div style={{ maxWidth: 1100, margin: "0 auto", padding: "0 1.25rem 2rem" }}>
          <DisclaimerFooter />
        </div>
      </body>
    </html>
  );
}
