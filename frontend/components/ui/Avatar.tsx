import { type HTMLAttributes } from 'react'
import { cn, getInitials } from '../../lib/utils'

type AvatarSize = 'xs' | 'sm' | 'md' | 'lg' | 'xl'

interface AvatarProps extends HTMLAttributes<HTMLDivElement> {
  name: string
  imageUrl?: string
  size?: AvatarSize
}

const sizeStyles: Record<AvatarSize, string> = {
  xs: 'w-6 h-6 text-xs',
  sm: 'w-8 h-8 text-xs',
  md: 'w-10 h-10 text-sm',
  lg: 'w-12 h-12 text-base',
  xl: 'w-16 h-16 text-xl',
}

const colorsByLetter: Record<string, string> = {
  A: 'bg-red-100 text-red-700',
  B: 'bg-orange-100 text-orange-700',
  C: 'bg-amber-100 text-amber-700',
  D: 'bg-yellow-100 text-yellow-700',
  E: 'bg-lime-100 text-lime-700',
  F: 'bg-green-100 text-green-700',
  G: 'bg-emerald-100 text-emerald-700',
  H: 'bg-teal-100 text-teal-700',
  I: 'bg-cyan-100 text-cyan-700',
  J: 'bg-sky-100 text-sky-700',
  K: 'bg-blue-100 text-blue-700',
  L: 'bg-indigo-100 text-indigo-700',
  M: 'bg-violet-100 text-violet-700',
  N: 'bg-purple-100 text-purple-700',
  O: 'bg-fuchsia-100 text-fuchsia-700',
  P: 'bg-pink-100 text-pink-700',
  default: 'bg-gray-100 text-gray-700',
}

function getAvatarColor(name: string): string {
  const firstChar = name.charAt(0).toUpperCase()
  return colorsByLetter[firstChar] ?? colorsByLetter.default
}

export function Avatar({ name, imageUrl, size = 'md', className, ...props }: AvatarProps) {
  const initials = getInitials(name)
  const colorClass = getAvatarColor(name)

  return (
    <div
      className={cn(
        'relative flex shrink-0 items-center justify-center rounded-full font-semibold overflow-hidden',
        sizeStyles[size],
        !imageUrl && colorClass,
        className,
      )}
      {...props}
    >
      {imageUrl ? (
        // eslint-disable-next-line @next/next/no-img-element
        <img
          src={imageUrl}
          alt={name}
          className="w-full h-full object-cover"
        />
      ) : (
        initials
      )}
    </div>
  )
}
