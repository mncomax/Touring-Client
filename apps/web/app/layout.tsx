import type { Metadata } from 'next';
import './globals.css';

export const metadata: Metadata = {
  title: 'Touring Client – KI-gestützte Tour-Planung',
  description: 'Planungs-Tool für Artist-Touring in der DACH-Region',
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="de" className="dark">
      <body>{children}</body>
    </html>
  );
}
