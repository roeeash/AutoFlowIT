import { useState } from 'react'
import ResolutionStep from './ResolutionStep'

export default function TicketDetail({ ticket }) {
  const [completedSteps, setCompletedSteps] = useState({})
  
  if (!ticket) {
    return (
      <div className="flex-1 flex items-center justify-center bg-white">
        <div className="text-gray-400">Loading...</div>
      </div>
    )
  }
  
  const resolution = ticket.resolution
  const extraction = ticket
  const steps = resolution?.plan?.resolution_steps || []
  const prerequisites = resolution?.plan?.prerequisites || {}
  const verification = resolution?.plan?.verification || []
  const summary = resolution?.plan?.summary || {}
  const rollback = resolution?.plan?.rollback || {}
  
  const completedCount = Object.values(completedSteps).filter(Boolean).length
  const progress = steps.length > 0 ? Math.round((completedCount / steps.length) * 100) : 0
  
  const handleToggleStep = (stepNum) => {
    setCompletedSteps(prev => ({
      ...prev,
      [stepNum]: !prev[stepNum]
    }))
  }
  
  const handleMarkResolved = () => {
    alert('Ticket marked as resolved!')
  }
  
  const handleEscalate = () => {
    alert('Ticket escalated to Tier 2!')
  }
  
  return (
    <div className="flex-1 p-6 overflow-y-auto bg-white min-w-0">
      <div className="mb-6">
        <h1 className="text-2xl font-bold">{ticket.ticketNumber}</h1>
        <p className="text-gray-600 mt-1">{ticket.shortDescription}</p>
        <div className="flex gap-2 mt-3">
          <span className="px-2 py-1 bg-red-100 text-red-700 rounded text-sm font-medium">
            {ticket.priorityLevel || 'N/A'}
          </span>
          <span className="px-2 py-1 bg-gray-100 rounded text-sm">
            {ticket.category || 'N/A'}
          </span>
          <span className="px-2 py-1 bg-gray-100 rounded text-sm">
            {ticket.state || 'N/A'}
          </span>
        </div>
        
        <div className="mt-4 grid grid-cols-2 gap-4 text-sm">
          <div>
            <span className="text-gray-500">Opened By:</span>
            <span className="ml-2">{ticket.openedBy || '-'}</span>
          </div>
          <div>
            <span className="text-gray-500">Assigned To:</span>
            <span className="ml-2">{ticket.assignedTo || 'Unassigned'}</span>
          </div>
        </div>
      </div>
      
      {summary.root_cause && (
        <div className="mb-6 p-4 bg-blue-50 rounded-lg">
          <h3 className="font-bold mb-2">Summary</h3>
          <div className="text-sm">
            <div><span className="text-gray-500">Root Cause:</span> {summary.root_cause}</div>
            <div><span className="text-gray-500">Risk:</span> {summary.risk_level}</div>
            <div><span className="text-gray-500">Reversible:</span> {summary.reversible}</div>
            {resolution?.confidence_score && (
              <div><span className="text-gray-500">Confidence:</span> {Math.round(resolution.confidence_score * 100)}%</div>
            )}
          </div>
        </div>
      )}
      
      {Object.keys(prerequisites).length > 0 && (
        <div className="mb-6 p-4 bg-yellow-50 rounded-lg">
          <h3 className="font-bold mb-2">Prerequisites</h3>
          <ul className="list-disc list-inside text-sm space-y-1">
            {prerequisites.access && <li>Access: {prerequisites.access}</li>}
            {prerequisites.backup && <li>Backup: {prerequisites.backup}</li>}
            {prerequisites.change_window && <li>Change Window: {prerequisites.change_window}</li>}
          </ul>
        </div>
      )}
      
      <div className="mb-6 overflow-visible">
        <h3 className="font-bold mb-3">Resolution Steps ({steps.length})</h3>
        <div className="space-y-3 overflow-visible">
          {steps.length === 0 ? (
            <div className="text-gray-400 p-4 text-center">No resolution steps available</div>
          ) : (
            steps.map(step => (
              <ResolutionStep 
                key={step.step} 
                step={step} 
                completed={completedSteps[step.step]}
                onToggle={handleToggleStep}
              />
            ))
          )}
        </div>
      </div>
      
      {steps.length > 0 && (
        <div className="mb-6">
          <div className="flex justify-between text-sm mb-1">
            <span>Completion</span>
            <span>{completedCount}/{steps.length} steps ({progress}%)</span>
          </div>
          <div className="w-full bg-gray-200 rounded-full h-3">
            <div className="bg-green-500 h-3 rounded-full transition-all" style={{ width: `${progress}%` }} />
          </div>
        </div>
      )}
      
      {verification.length > 0 && (
        <div className="mb-6 p-4 bg-gray-50 rounded-lg">
          <h3 className="font-bold mb-2">Verification Checks</h3>
          <div className="space-y-2">
            {verification.map((check, i) => (
              <div key={i} className="text-sm">
                <div className="font-medium">{check.check}</div>
                <div className="text-gray-600">How: {check.how}</div>
                <div className="text-green-600">Expected: {check.expected_result}</div>
              </div>
            ))}
          </div>
        </div>
      )}
      
      {rollback.available && (
        <div className="mb-6 p-4 bg-red-50 rounded-lg">
          <h3 className="font-bold mb-2">Rollback Steps</h3>
          <ol className="list-decimal list-inside text-sm">
            {rollback.steps?.map((step, i) => (
              <li key={i}>{step}</li>
            ))}
          </ol>
        </div>
      )}
      
      <div className="flex gap-3 pt-4 border-t">
        <button onClick={handleMarkResolved} className="px-4 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 font-medium">
          ✓ Mark Resolved
        </button>
        <button onClick={handleEscalate} className="px-4 py-2 bg-red-600 text-white rounded-lg hover:bg-red-700 font-medium">
          ↑ Escalate to Tier 2
        </button>
      </div>
    </div>
  )
}