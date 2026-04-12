import fs from 'fs'
import path from 'path'
import { fileURLToPath } from 'url'

const __filename = fileURLToPath(import.meta.url)
const __dirname = path.dirname(__filename)

const DATA_DIR = path.join(__dirname, '..', 'data')
const PRIORITIES = ['priority_1_critical', 'priority_2_high', 'priority_3_moderate', 'priority_4_low', 'priority_5_planning']

export function loadAllTickets() {
  const tickets = []
  
  for (const priority of PRIORITIES) {
    const dir = path.join(DATA_DIR, 'extractions', priority)
    if (!fs.existsSync(dir)) continue
    
    const files = fs.readdirSync(dir).filter(f => f.endsWith('_raw.json'))
    for (const file of files) {
      try {
        const filePath = path.join(dir, file)
        const content = fs.readFileSync(filePath, 'utf8')
        const data = JSON.parse(content)
        tickets.push({
          ticketNumber: data.ticket_number,
          priority: priority,
          shortDescription: data.incident?.short_description || '',
          description: data.incident?.description || '',
          category: data.incident?.category || '',
          state: data.incident?.state || '',
          priorityLevel: data.incident?.priority || '',
          impact: data.incident?.impact || '',
          openedBy: data.incident?.opened_by?.display_value || '',
          assignedTo: data.incident?.assigned_to?.display_value || '',
          openedAt: data.incident?.opened_at || '',
        })
      } catch (e) {
        console.error('Error loading', file, e)
      }
    }
  }
  return tickets
}

export function loadResolutionPlan(ticketNumber) {
  for (const priority of PRIORITIES) {
    const filePath = path.join(DATA_DIR, 'resolution_plans', priority, `${ticketNumber}_resolution.json`)
    if (fs.existsSync(filePath)) {
      const content = fs.readFileSync(filePath, 'utf8')
      return JSON.parse(content)
    }
  }
  return null
}

export function loadExtraction(ticketNumber) {
  for (const priority of PRIORITIES) {
    const filePath = path.join(DATA_DIR, 'extractions', priority, `${ticketNumber}_raw.json`)
    if (fs.existsSync(filePath)) {
      const content = fs.readFileSync(filePath, 'utf8')
      return JSON.parse(content)
    }
  }
  return null
}

export function getPriorityCounts(tickets) {
  const counts = { all: tickets.length }
  for (const p of PRIORITIES) {
    counts[p] = tickets.filter(t => t.priority === p).length
  }
  return counts
}