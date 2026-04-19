export default function DecisionFilter({ options, selected, onSelect }) {
  const getDecisionColor = (id) => {
    const colors = {
      'all': 'blue',
      'plans': 'green',
      'tier2': 'orange',
      'immediate': 'red',
    }
    return colors[id] || 'blue'
  }

  return (
    <div className="bg-white border-b px-4 py-2 flex gap-2">
      {options.map(opt => (
        <button
          key={opt.id}
          onClick={() => onSelect(opt.id)}
          className={`px-3 py-1 rounded-full text-sm font-medium transition-colors ${
            selected === opt.id
              ? `bg-${getDecisionColor(opt.id)}-600 text-white`
              : `bg-${getDecisionColor(opt.id)}-100 text-${getDecisionColor(opt.id)}-700 hover:bg-${getDecisionColor(opt.id)}-200`
          }`}
        >
          {opt.label} ({opt.count})
        </button>
      ))}
    </div>
  )
}