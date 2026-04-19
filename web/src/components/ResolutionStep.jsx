import { useState } from 'react'

export default function ResolutionStep({ step, completed, onToggle }) {
  return (
    <div className={`p-4 rounded-lg border transition-colors min-h-[80px] ${
      completed ? 'bg-green-50 border-green-200' : 'bg-white border-gray-200'
    }`}>
      <div className="flex items-start gap-3">
        <input 
          type="checkbox" 
          checked={completed || false} 
          onChange={() => onToggle(step.step)}
          className="mt-1 w-5 h-5 rounded text-green-600 flex-shrink-0"
        />
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 flex-wrap">
            <span className="font-bold text-gray-700">Step {step.step}:</span>
            <span className="text-gray-800 break-words">{step.title}</span>
          </div>
          <div className="mt-2 text-sm text-gray-600 bg-gray-50 p-2 rounded break-words whitespace-normal">
            {step.action}
          </div>
          <div className="mt-2 text-sm text-green-700 bg-green-100 px-2 py-1 rounded break-words">
            Expected: {step.expected}
          </div>
          <div className="mt-2 text-xs text-gray-400 break-words">
            Source: {step.source}
          </div>
        </div>
      </div>
    </div>
  )
}