import { ReactNode } from 'react'
import { LucideIcon } from 'lucide-react'

interface KPICardProps {
  title: string
  value: string | number | ReactNode
  icon: LucideIcon
  subtitle?: string
  action?: ReactNode
  className?: string
}

const KPICard = ({ title, value, icon: Icon, subtitle, action, className = "" }: KPICardProps) => {
  return (
    <div className={`card hover:shadow-lg transition-shadow duration-200 ${className}`}>
      <div className="flex items-start justify-between">
        <div className="flex-1">
          <div className="flex items-center gap-2 text-gray-600 mb-2">
            <Icon className="w-5 h-5" />
            <span className="text-sm font-medium">{title}</span>
          </div>
          <div className="text-2xl font-bold text-gray-900 mb-1">{value}</div>
          {subtitle && <div className="text-sm text-gray-500">{subtitle}</div>}
        </div>
        {action && <div className="ml-4">{action}</div>}
      </div>
    </div>
  )
}

export default KPICard



