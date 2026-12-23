import "@fontsource-variable/hahmlet/wght.css";
import "@fontsource/ibm-plex-sans-kr/400.css";
import "@fontsource/ibm-plex-sans-kr/600.css";
import "./globals.css";

import type { Metadata, Viewport } from "next";
import type { ReactNode } from "react";

export const metadata: Metadata = {
  title: "이상거래 심사",
  description: "카드 거래의 사기 위험과 의심 사유를 확인하는 화면",
};

export const viewport: Viewport = { themeColor: "#e9f0ec" };

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="ko">
      <body>{children}</body>
    </html>
  );
}
