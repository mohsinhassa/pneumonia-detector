import { Inter } from 'next/font/google'
import './globals.css'
import { Toaster } from '@/components/ui/sonner'

const inter = Inter({ subsets: ['latin'] })

export const metadata = {
  title: 'Pneumonia Detection AI - CNN-Based X-Ray Analysis',
  description: 'AI-powered pneumonia detection system using deep learning CNN model for chest X-ray analysis',
  keywords: 'pneumonia detection, AI diagnosis, chest x-ray, CNN, medical AI'
}

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <body className={inter.className}>
        {children}
        <Toaster />
      </body>
    </html>
  )
}
