export default function PriorityFilter({ priorities, selected, onSelect, getPriorityColor }) {
  const getBgColor = (color, isSelected) => {
    if (!isSelected) return 'bg-gray-100 hover:bg-gray-200 text-gray-700'
    const colors = {
      red: 'bg-red-600 hover:bg-red-700 text-white',
      orange: 'bg-orange-500 hover:bg-orange-600 text-white',
      yellow: 'bg-yellow-500 hover:bg-yellow-600 text-white',
      green: 'bg-green-600 hover:bg-green-700 text-white',
      blue: 'bg-blue-600 hover:bg-blue-700 text-white',
    }
    return colors[color] || 'bg-blue-600 text-white'
  }
  
  return (
    <div className="flex gap-2 p-4 bg-white border-b overflow-x-auto">
      {priorities.map(p => {
        const isSelected = selected === p.id
        const bgClass = isSelected ? getBgColor(p.color, true) : 'bg-gray-100 hover:bg-gray-200 text-gray-700'
        
        return (
          <button
            key={p.id}
            onClick={() => onSelect(p.id)}
            className={`px-4 py-2 rounded-full font-medium transition-all ${bgClass}`}
          >
            {p.label} ({p.count})
          </button>
        )
      })}
    </div>
  )
}