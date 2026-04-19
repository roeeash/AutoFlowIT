import { useState, useEffect } from 'react'
import ticketsData from './data/tickets.json'
import PriorityFilter from './components/PriorityFilter'
import DecisionFilter from './components/DecisionFilter'
import TicketList from './components/TicketList'
import TicketDetail from './components/TicketDetail'

function App() {
  const [tickets, setTickets] = useState([])
  const [selectedPriority, setSelectedPriority] = useState('all')
  const [selectedDecision, setSelectedDecision] = useState('all')
  const [selectedTicket, setSelectedTicket] = useState(null)
  
  useEffect(() => {
    setTickets(ticketsData)
  }, [])
  
  const getPriorityColor = (id) => {
    const colors = {
      'all': 'blue',
      'priority_1_critical': 'red',
      'priority_2_high': 'orange',
      'priority_3_moderate': 'yellow',
      'priority_4_low': 'green',
      'priority_5_planning': 'blue'
    }
    return colors[id] || 'blue'
  }

  const getDecisionValue = (ticket) => {
    const decision = ticket.resolution?.decision || ''
    if (decision === 'GENERATE_PLAN' || decision === 'GENERATE_PLAN_REVIEW') return 'plans'
    if (decision === 'ESCALATE_TIER2') return 'tier2'
    if (decision === 'ESCALATE_IMMEDIATE') return 'immediate'
    return 'unknown'
  }
  
  const priorityCounts = {
    all: tickets.length,
    'priority_1_critical': tickets.filter(t => t.priority === 'priority_1_critical').length,
    'priority_2_high': tickets.filter(t => t.priority === 'priority_2_high').length,
    'priority_3_moderate': tickets.filter(t => t.priority === 'priority_3_moderate').length,
    'priority_4_low': tickets.filter(t => t.priority === 'priority_4_low').length,
    'priority_5_planning': tickets.filter(t => t.priority === 'priority_5_planning').length,
  }
  
  const priorities = [
    { id: 'all', label: 'All', count: priorityCounts.all, color: 'blue' },
    { id: 'priority_1_critical', label: 'P1 Critical', count: priorityCounts['priority_1_critical'], color: 'red' },
    { id: 'priority_2_high', label: 'P2 High', count: priorityCounts['priority_2_high'], color: 'orange' },
    { id: 'priority_3_moderate', label: 'P3 Moderate', count: priorityCounts['priority_3_moderate'], color: 'yellow' },
    { id: 'priority_4_low', label: 'P4 Low', count: priorityCounts['priority_4_low'], color: 'green' },
    { id: 'priority_5_planning', label: 'P5 Planning', count: priorityCounts['priority_5_planning'], color: 'blue' },
  ]

  const decisionCounts = {
    all: tickets.length,
    plans: tickets.filter(t => getDecisionValue(t) === 'plans').length,
    tier2: tickets.filter(t => getDecisionValue(t) === 'tier2').length,
    immediate: tickets.filter(t => getDecisionValue(t) === 'immediate').length,
  }

  const decisions = [
    { id: 'all', label: 'All', count: decisionCounts.all },
    { id: 'plans', label: 'Plans', count: decisionCounts.plans },
    { id: 'tier2', label: 'Tier 2', count: decisionCounts.tier2 },
    { id: 'immediate', label: 'Immediate', count: decisionCounts.immediate },
  ]
  
  const filteredTickets = tickets.filter(t => {
    const matchesPriority = selectedPriority === 'all' || t.priority === selectedPriority
    const matchesDecision = selectedDecision === 'all' || getDecisionValue(t) === selectedDecision
    return matchesPriority && matchesDecision
  })
  
  const currentTicket = tickets.find(t => t.ticketNumber === selectedTicket)
  
  return (
    <div className="h-screen flex flex-col bg-gray-50">
      <header className="bg-blue-900 text-white p-4 shadow-lg">
        <div className="flex items-center justify-between">
          <h1 className="text-xl font-bold">IT Resolution Dashboard</h1>
        </div>
      </header>
      
      <PriorityFilter 
        priorities={priorities} 
        selected={selectedPriority} 
        onSelect={setSelectedPriority}
        getPriorityColor={getPriorityColor}
      />
      
      <DecisionFilter
        options={decisions}
        selected={selectedDecision}
        onSelect={setSelectedDecision}
      />
      
      <div className="flex flex-1 overflow-hidden">
        <TicketList 
          tickets={filteredTickets} 
          selected={selectedTicket} 
          onSelect={setSelectedTicket}
          getPriorityColor={getPriorityColor}
        />
        
        {selectedTicket && currentTicket ? (
          <TicketDetail 
            ticket={currentTicket}
          />
        ) : (
          <div className="flex-1 flex items-center justify-center bg-white">
            <div className="text-gray-400">Select a ticket to view details</div>
          </div>
        )}
      </div>
    </div>
  )
}

export default App