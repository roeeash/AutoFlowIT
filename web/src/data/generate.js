import fs from 'fs'
import path from 'path'

const DATA_DIR = path.join(__dirname, '..', 'data')
const PRIORITIES = ['priority_1_critical', 'priority_2_high', 'priority_3_moderate', 'priority_4_low', 'priority_5_planning']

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
      
      // Also load resolution plan
      let resolution = null
      const resDir = path.join(DATA_DIR, 'resolution_plans', priority)
      const resFile = path.join(resDir, `${data.ticket_number}_resolution.json`)
      if (fs.existsSync(resFile)) {
        resolution = JSON.parse(fs.readFileSync(resFile, 'utf8'))
      }
      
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
        resolution: resolution
      })
    } catch (e) {
      console.error('Error loading', file, e)
    }
  }
}

// Write to JSON
const output = JSON.stringify(tickets, null, 2)
fs.writeFileSync(path.join(__dirname, 'tickets.json'), output)
console.log(`Wrote ${tickets.length} tickets to tickets.json`)