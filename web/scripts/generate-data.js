import fs from 'fs'
import path from 'path'
import { fileURLToPath } from 'url'

const __filename = fileURLToPath(import.meta.url)
const __dirname = path.dirname(__filename)

const DATA_DIR = path.join(__dirname, '..', '..', 'data')
const PRIORITIES = ['priority_1_critical', 'priority_2_high', 'priority_3_moderate', 'priority_4_low', 'priority_5_planning']

let tickets = []

for (const priority of PRIORITIES) {
  const dir = path.join(DATA_DIR, 'extractions', priority)
  if (!fs.existsSync(dir)) continue
  
  const files = fs.readdirSync(dir).filter(f => f.endsWith('_raw.json'))
  
  for (const file of files) {
    try {
      const data = JSON.parse(fs.readFileSync(path.join(dir, file), 'utf8'))
      
      let resolution = null
      const resFile = path.join(DATA_DIR, 'resolution_plans', priority, data.ticket_number + '_resolution.json')
      if (fs.existsSync(resFile)) {
        resolution = JSON.parse(fs.readFileSync(resFile, 'utf8'))
      }
      
      tickets.push({
        ticketNumber: data.ticket_number,
        priority: priority,
        shortDescription: data.incident?.short_description || '',
        category: data.incident?.category || '',
        state: data.incident?.state || '',
        priorityLevel: data.incident?.priority || '',
        openedBy: data.incident?.opened_by?.display_value || '',
        assignedTo: data.incident?.assigned_to?.display_value || '',
        resolution: resolution
      })
    } catch (e) {
      console.error('Error:', file, e.message)
    }
  }
}

console.log('Total tickets:', tickets.length)
fs.writeFileSync(path.join(__dirname, 'tickets.json'), JSON.stringify(tickets))
console.log('Written to tickets.json')