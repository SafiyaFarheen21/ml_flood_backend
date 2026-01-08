import { describe, it, expect } from 'vitest'
import { render, screen } from '@testing-library/react'
import KPICard from '../KPICard'
import { AlertTriangle } from 'lucide-react'

describe('KPICard', () => {
  it('renders title and value', () => {
    render(
      <KPICard
        title="Test KPI"
        value="100"
        icon={AlertTriangle}
      />
    )
    
    expect(screen.getByText('Test KPI')).toBeInTheDocument()
    expect(screen.getByText('100')).toBeInTheDocument()
  })

  it('renders subtitle when provided', () => {
    render(
      <KPICard
        title="Test KPI"
        value="100"
        icon={AlertTriangle}
        subtitle="Subtitle text"
      />
    )
    
    expect(screen.getByText('Subtitle text')).toBeInTheDocument()
  })
})



