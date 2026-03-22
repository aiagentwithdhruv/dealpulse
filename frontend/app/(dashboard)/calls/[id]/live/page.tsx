'use client'

import { use, useEffect } from 'react'
import { useRouter } from 'next/navigation'
import { ArrowLeft } from 'lucide-react'
import { useLiveCall } from '../../../../../hooks/useLiveCall'
import { LiveCallView } from '../../../../../components/calls/LiveCallView'
import { Button } from '../../../../../components/ui/Button'
import { PageSpinner } from '../../../../../components/ui/Spinner'
import { ROUTES } from '../../../../../lib/constants'

interface PageProps {
  params: Promise<{ id: string }>
}

export default function LiveCallPage({ params }: PageProps) {
  const { id } = use(params)
  const router = useRouter()

  const {
    transcript,
    objections,
    suggestions,
    dealScore,
    callMetrics,
    isCallActive,
    connectionStatus,
    startCall,
    endCall,
    submitSuggestionFeedback,
  } = useLiveCall(id)

  useEffect(() => {
    startCall(id).catch((err) => {
      console.error('Failed to start call:', err)
    })
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id])

  const handleEndCall = () => {
    endCall()
    router.replace(ROUTES.CALL_DETAIL(id))
  }

  if (connectionStatus === 'connecting') {
    return (
      <div className="flex flex-col items-center justify-center h-full gap-4">
        <PageSpinner />
        <p className="text-sm text-text-muted">Connecting to live call...</p>
      </div>
    )
  }

  return (
    <div className="flex flex-col h-full">
      <div className="flex items-center gap-3 px-4 py-2.5 border-b border-border bg-surface">
        <Button
          variant="tertiary"
          size="sm"
          icon={<ArrowLeft size={15} />}
          onClick={() => router.push(ROUTES.CALLS)}
          className="rounded-md"
        >
          Exit
        </Button>
        <p className="text-sm text-text-muted">Live Call — {id.slice(0, 8)}</p>
      </div>

      <div className="flex-1 min-h-0">
        <LiveCallView
          callId={id}
          transcript={transcript}
          objections={objections}
          suggestions={suggestions}
          dealScore={dealScore}
          callMetrics={callMetrics}
          connectionStatus={connectionStatus}
          isCallActive={isCallActive}
          onEndCall={handleEndCall}
          onSuggestionFeedback={submitSuggestionFeedback}
        />
      </div>
    </div>
  )
}
