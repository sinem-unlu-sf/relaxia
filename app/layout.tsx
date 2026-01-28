import type { Metadata } from 'next'
import './globals.css'

export const metadata: Metadata = {
  title: 'Relaxia - AR Text Reader',
  description: 'AR accessibility tool for dyslexic users',
}

export default function RootLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  )
}
