import type { Metadata } from 'next'
import { Zap } from 'lucide-react'

export const metadata: Metadata = {
  title: 'Sign In',
}

export default function AuthLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="min-h-screen bg-bg flex flex-col items-center justify-center p-4">
      <div className="mb-8 flex flex-col items-center gap-3">
        <div className="w-12 h-12 rounded-2xl bg-brand flex items-center justify-center">
          <Zap size={24} className="text-white" />
        </div>
        <div className="text-center">
          <h1 className="text-2xl font-bold text-text-primary">DealPulse</h1>
          <p className="text-sm text-text-muted mt-0.5">AI Sales Intelligence Platform</p>
        </div>
      </div>
      <div className="w-full max-w-md">
        {children}
      </div>
    </div>
  )
}
