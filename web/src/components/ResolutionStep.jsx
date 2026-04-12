import { useState } from 'react'

export default function ResolutionStep({ step, completed, onToggle }) {
  return (
    <div className={`p-4 rounded-lg border transition-colors ${
      completed ? 'bg-green-50 border-green-200' : 'bg-white border-gray-200'
    }`}>
      <div className="flex items-start gap-3">
        <input 
          type="checkbox" 
          checked={completed || false} 
          onChange={() => onToggle(step.step)}
          className="mt-1 w-5 h-5 rounded text-green-600"
        />
        <div className="flex-1">
          <div className="flex items-center gap-2">
            <span className="font-bold text-gray-700">Step {step.step}:</span>
            <span className="text-gray-800">{step.title}</span>
          </div>
          <div className="mt-2 text-sm text-gray-600 bg-gray-50 p-2 rounded">
            {step.action}
          </div>
          <div className="mt-2 text-sm text-green-700 bg-green-100 px-2 py-1 rounded">
            Expected: {step.expected}
          </div>
          <div className="mt-2 text-xs text-gray-400">
            Source: {step.source}
          </div>
        </div>
      </div>
    </div>
  )
}