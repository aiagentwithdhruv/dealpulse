import { type HTMLAttributes } from 'react'
import { cn } from '../../lib/utils'

interface CardProps extends HTMLAttributes<HTMLDivElement> {
  header?: React.ReactNode
  footer?: React.ReactNode
  padding?: 'none' | 'sm' | 'md' | 'lg'
}

const paddingStyles = {
  none: '',
  sm: 'p-4',
  md: 'p-5',
  lg: 'p-6',
}

export function Card({
  header,
  footer,
  padding = 'md',
  className,
  children,
  ...props
}: CardProps) {
  return (
    <div
      className={cn(
        'bg-surface border border-border rounded-lg',
        className,
      )}
      {...props}
    >
      {header && (
        <div className="px-5 py-4 border-b border-border">{header}</div>
      )}
      <div className={cn(header || footer ? paddingStyles[padding] : paddingStyles[padding])}>
        {children}
      </div>
      {footer && (
        <div className="px-5 py-4 border-t border-border bg-bg/50 rounded-b-lg">{footer}</div>
      )}
    </div>
  )
}

export function CardHeader({
  className,
  children,
  ...props
}: HTMLAttributes<HTMLDivElement>) {
  return (
    <div className={cn('flex items-center justify-between', className)} {...props}>
      {children}
    </div>
  )
}

export function CardTitle({
  className,
  children,
  ...props
}: HTMLAttributes<HTMLHeadingElement>) {
  return (
    <h3
      className={cn('text-card-title text-text-primary font-semibold', className)}
      {...props}
    >
      {children}
    </h3>
  )
}
