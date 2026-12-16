import type { ReactNode } from "react";
import "./globals.css";

export const metadata = { title: "Настройки проекта · Skill Design" };

export default function Layout({ children }: { children: ReactNode }) {
  return (
    <html lang="ru" data-design-style="precise" data-design-theme="light">
      <head>
        <link rel="stylesheet" href="/tokens.css" />
        <link rel="stylesheet" href="/appearance-presets.css" />
      </head>
      <body>{children}</body>
    </html>
  );
}
