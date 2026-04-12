export default function TicketList({ tickets, selected, onSelect, getPriorityColor }) {
  const getPriorityBadge = (priority) => {
    const badges = {
      'priority_1_critical': 'bg-red-100 text-red-700',
      'priority_2_high': 'bg-orange-100 text-orange-700',
      'priority_3_moderate': 'bg-yellow-100 text-yellow-700',
      'priority_4_low': 'bg-green-100 text-green-700',
      'priority_5_planning': 'bg-blue-100 text-blue-700',
    }
    return badges[priority] || 'bg-gray-100 text-gray-700'
  }
  
  return (
    <div className="w-72 border-r bg-gray-50 overflow-y-auto">
      {tickets.length === 0 ? (
        <div className="p-4 text-gray-400 text-center">No tickets found</div>
      ) : (
        tickets.map(ticket => (
          <div 
            key={ticket.ticketNumber}
            onClick={() => onSelect(ticket.ticketNumber)}
            className={`p-3 border-b cursor-pointer transition-colors ${
              selected === ticket.ticketNumber 
                ? 'bg-blue-50 border-l-4 border-l-blue-500' 
                : 'hover:bg-gray-100'
            }`}
          >
            <div className="flex items-center justify-between">
              <span className="font-medium text-sm">{ticket.ticketNumber}</span>
              <span className={`text-xs px-2 py-0.5 rounded ${getPriorityBadge(ticket.priority)}`}>
                {ticket.priority.replace('priority_', 'P')}
              </span>
            </div>
            <div className="text-sm text-gray-600 truncate mt-1">
              {ticket.shortDescription || 'No description'}
            </div>
            <div className="flex gap-2 mt-1 text-xs text-gray-400">
              <span>{ticket.category || '-'}</span>
              <span>•</span>
              <span>{ticket.state || '-'}</span>
            </div>
          </div>
        ))
      )}
    </div>
  )
}